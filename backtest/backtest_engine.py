import pandas as pd
from database.db_manager import DBManager

from costs.cost_engine import CostEngine
from risk.risk_overlay import RiskOverlay
from portfolio.portfolio_builder import PortfolioBuilder
from config.settings import REBALANCE_FREQUENCY


class BacktestEngine:
    def __init__(
        self,
        db: DBManager,
        initial_capital: float = 1_000_000
    ):
        self.db = db
        self.initial_capital = initial_capital

        self.cost_engine = CostEngine()
        self.risk = RiskOverlay(db)
        self.portfolio_builder = PortfolioBuilder(db)

    # -------------------------------------------------
    # Rebalance calendar (PIT-safe)
    # -------------------------------------------------
    def _get_rebalance_dates(self):
        dates = self.db.read_df("""
            SELECT DISTINCT date
            FROM prices
            ORDER BY date
        """)

        dates["date"] = pd.to_datetime(
            dates["date"],
            format="mixed",
            errors="coerce"
        )

        dates = dates.dropna(subset=["date"])

        freq = {
            "monthly": "M",
            "quarterly": "Q"
        }.get(REBALANCE_FREQUENCY.lower(), "Q")

        return (
            dates["date"]
            .dt.to_period(freq)
            .drop_duplicates()
            .dt.to_timestamp()
            .sort_values()
        )

    # -------------------------------------------------
    # Backtest runner
    # -------------------------------------------------
    def run(self):
        rebalance_dates = self._get_rebalance_dates()
        if rebalance_dates.empty:
            raise ValueError("No rebalance dates found")

        equity = self.initial_capital
        equity_curve = []
        prev_weights = {}

        for i in range(len(rebalance_dates) - 1):

            rebalance_date = rebalance_dates.iloc[i]
            next_date = rebalance_dates.iloc[i + 1]

            # ----------------------------------
            # Build portfolio (PIT-safe)
            # ----------------------------------
            portfolio = self.portfolio_builder.build(
                as_of_date=rebalance_date.strftime("%Y-%m-%d")
            )

            if portfolio.empty:
                equity_curve.append({
                    "date": rebalance_date,
                    "equity": equity
                })
                continue

            weight_map = dict(
                zip(portfolio["symbol"], portfolio["weight"])
            )

            # ----------------------------------
            # Risk overlay (uses PAST equity only)
            # ----------------------------------
            risk_mult = self.risk.total_risk_multiplier(
                date=rebalance_date,
                equity_curve=equity_curve
            )

            weight_map = {
                k: v * risk_mult
                for k, v in weight_map.items()
            }

            # ----------------------------------
            # Transaction costs (on rebalance)
            # ----------------------------------
            cost = self.cost_engine.calculate_portfolio_cost(
                prev_weights=prev_weights,
                new_weights=weight_map,
                equity=equity
            )

            equity -= cost

            # ----------------------------------
            # Portfolio return (FULL HOLD PERIOD)
            # ----------------------------------
            period_return = 0.0

            for symbol, weight in weight_map.items():
                price_df = self.db.read_df(f"""
                    SELECT date, close
                    FROM prices p
                    JOIN stocks s ON s.stock_id = p.stock_id
                    WHERE s.symbol = '{symbol}'
                      AND date BETWEEN
                          '{rebalance_date.strftime("%Y-%m-%d")}'
                      AND '{next_date.strftime("%Y-%m-%d")}'
                    ORDER BY date
                """)

                if price_df is None or len(price_df) < 2:
                    continue

                start = price_df.iloc[0]["close"]
                end = price_df.iloc[-1]["close"]

                ret = end / start - 1
                period_return += weight * ret

            equity *= (1 + period_return)

            # ----------------------------------
            # Save state
            # ----------------------------------
            equity_curve.append({
                "date": next_date,
                "equity": equity
            })

            prev_weights = weight_map.copy()

        return pd.DataFrame(equity_curve)
