import pandas as pd
import numpy as np
from database.db_manager import DBManager
from costs.cost_engine import CostEngine
from risk.risk_overlay import RiskOverlay


class BacktestEngine:
    def __init__(
        self,
        db,
        initial_capital=1_000_000,
        rebalance_freq="M"  # Monthly
    ):
        self.db = db
        self.initial_capital = initial_capital
        self.rebalance_freq = rebalance_freq

        self.cost_engine = CostEngine()
        self.risk = RiskOverlay(db)

    def run(self):
        # ----------------------------------
        # Load signals
        # ----------------------------------
        signals = self.db.read_df("""
            SELECT
                s.date,
                st.symbol,
                s.signal,
                s.conviction
            FROM signals s
            JOIN stocks st
                ON st.stock_id = s.stock_id
            WHERE s.signal = 'BUY'
            ORDER BY s.date
        """)
        if signals.empty:
            raise ValueError("No BUY signals found for backtest")

        signals["date"] = pd.to_datetime(signals["date"])

        # ----------------------------------
        # Build rebalance calendar
        # ----------------------------------
        rebalance_dates = (
            signals["date"]
            .dt.to_period(self.rebalance_freq)
            .drop_duplicates()
            .dt.to_timestamp()
        )

        # ----------------------------------
        # State variables
        # ----------------------------------
        equity = self.initial_capital
        equity_curve = []

        prev_weights = {}   # 🔑 IMPORTANT FIX

        # ----------------------------------
        # Backtest loop
        # ----------------------------------
        for date in rebalance_dates:
            tradable = signals[signals["date"] <= date].copy()

            if tradable.empty:
                equity_curve.append({"date": date, "equity": equity})
                continue

            # Use latest signal per stock
            tradable = (
                tradable
                .sort_values("date")
                .groupby("symbol")
                .tail(1)
                .copy()
            )

            # Normalize conviction → weights
            tradable.loc[:, "weight"] = (
                tradable["conviction"] / tradable["conviction"].sum()
            )

            weight_map = dict(
                zip(tradable["symbol"], tradable["weight"])
            )

            # ----------------------------------
            # Risk overlay
            # ----------------------------------
            risk_mult = self.risk.total_risk_multiplier(
                date=date,
                equity_curve=equity_curve
            )

            weight_map = {
                k: v * risk_mult for k, v in weight_map.items()
            }

            # ----------------------------------
            # Transaction costs
            # ----------------------------------
            cost = self.cost_engine.calculate_portfolio_cost(
                prev_weights=prev_weights,
                new_weights=weight_map,
                equity=equity
            )

            equity -= cost

            # ----------------------------------
            # Portfolio return calculation
            # ----------------------------------
            portfolio_return = 0.0

            for symbol, weight in weight_map.items():
                price_df = self.db.read_df(f"""
                    SELECT p.date, p.close
                    FROM prices p
                    JOIN stocks s
                        ON s.stock_id = p.stock_id
                    WHERE s.symbol = '{symbol}'
                      AND p.date <= '{date}'
                    ORDER BY p.date DESC
                    LIMIT 2
                """)

                if len(price_df) < 2:
                    continue

                ret = (
                    price_df.iloc[0]["close"] /
                    price_df.iloc[1]["close"] - 1
                )

                portfolio_return += weight * ret

            equity *= (1 + portfolio_return)

            # ----------------------------------
            # Save state
            # ----------------------------------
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
