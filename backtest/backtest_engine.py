import pandas as pd
from database.db_manager import DBManager
from costs.cost_engine import CostEngine
from risk.risk_overlay import RiskOverlay
from portfolio.portfolio_builder import PortfolioBuilder


class BacktestEngine:
    def __init__(
        self,
        db: DBManager,
        initial_capital: float = 1_000_000,
        rebalance_freq: str = "M"  # Monthly
    ):
        self.db = db
        self.initial_capital = initial_capital
        self.rebalance_freq = rebalance_freq

        self.cost_engine = CostEngine()
        self.risk = RiskOverlay(db)
        self.portfolio_builder = PortfolioBuilder(db)

    # -------------------------------------------------
    # Rebalance calendar (ALWAYS RETURNS A SERIES)
    # -------------------------------------------------
    def _get_rebalance_dates(self):
        dates = self.db.read_df("""
            SELECT DISTINCT date
            FROM prices
            ORDER BY date
        """)

        if dates is None or dates.empty:
            return pd.Series(dtype="datetime64[ns]")

        dates["date"] = pd.to_datetime(
            dates["date"],
            errors="coerce",
            format="mixed"
        )

        dates = dates.dropna(subset=["date"])

        rebalance_dates = (
            dates["date"]
            .dt.to_period(self.rebalance_freq)
            .drop_duplicates()
            .dt.to_timestamp()
        )

        return rebalance_dates

    # -------------------------------------------------
    # Backtest runner
    # -------------------------------------------------
    def run(self):
        # ----------------------------------
        # Rebalance calendar
        # ----------------------------------
        rebalance_dates = self._get_rebalance_dates()
        if rebalance_dates is None or rebalance_dates.empty:
            raise ValueError("No rebalance dates found")

        # ----------------------------------
        # State
        # ----------------------------------
        equity = self.initial_capital
        equity_curve = []
        prev_weights = {}

        # ----------------------------------
        # Backtest loop
        # ----------------------------------
        for date in rebalance_dates:

            # ------------------------------
            # Build portfolio (Top-25)
            # ------------------------------
            portfolio = self.portfolio_builder.build(as_of_date=date.strftime("%Y-%m-%d"))

            if portfolio is None or portfolio.empty:
                equity_curve.append({"date": date, "equity": equity})
                continue

            positions = portfolio

            weight_map = dict(
                zip(positions["symbol"], positions["weight"])
            )

            # ------------------------------
            # Risk overlay
            # ------------------------------
            risk_mult = self.risk.total_risk_multiplier(
                date=date,
                equity_curve=equity_curve
            )

            weight_map = {
                symbol: weight * risk_mult
                for symbol, weight in weight_map.items()
            }
            
            exposure = sum(weight_map.values())
            # print(
            #     f"{date.date()} | Holdings: {len(weight_map)} | "
            #     f"Exposure: {exposure:.2f}"
            # )
            
#             total_weight = sum(weight_map.values())

#             if total_weight > 0:
#                 weight_map = {
#                     k: v / total_weight
#                     for k, v in weight_map.items()
#                 }

            
            # ------------------------------
            # Transaction costs
            # ------------------------------
            cost = self.cost_engine.calculate_portfolio_cost(
                prev_weights=prev_weights,
                new_weights=weight_map,
                equity=equity
            )

            equity -= cost

            # ------------------------------
            # Portfolio return
            # ------------------------------
            portfolio_return = 0.0

            date_str = date.strftime("%Y-%m-%d")

            for symbol, weight in weight_map.items():
                price_df = self.db.read_df(f"""
                    SELECT p.date, p.close
                    FROM prices p
                    JOIN stocks s
                        ON s.stock_id = p.stock_id
                    WHERE s.symbol = '{symbol}'
                      AND p.date <= '{date_str}'
                    ORDER BY p.date DESC
                    LIMIT 2
                """)

                if price_df is None or len(price_df) < 2:
                    continue

                ret = (
                    price_df.iloc[0]["close"] /
                    price_df.iloc[1]["close"] - 1
                )

                portfolio_return += weight * ret

            equity *= (1 + portfolio_return)

            # ------------------------------
            # Save state
            # ------------------------------
            equity_curve.append({
                "date": date,
                "equity": equity
            })

            prev_weights = weight_map.copy()

        # ----------------------------------
        # Final result
        # ----------------------------------
        equity_curve = pd.DataFrame(equity_curve)
        equity_curve["date"] = pd.to_datetime(equity_curve["date"])

        return equity_curve
