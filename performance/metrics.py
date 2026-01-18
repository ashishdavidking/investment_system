import numpy as np
import pandas as pd


class PerformanceMetrics:
    def __init__(self, equity_curve: pd.DataFrame):
        """
        equity_curve columns: [date, equity]
        """
        self.df = equity_curve.copy()
        self.df["date"] = pd.to_datetime(self.df["date"])
        self.df = self.df.sort_values("date")

        self.df["returns"] = self.df["equity"].pct_change().fillna(0)

    # -----------------------------------
    # CAGR
    # -----------------------------------
    def cagr(self):
        start_value = self.df["equity"].iloc[0]
        end_value = self.df["equity"].iloc[-1]

        years = (self.df["date"].iloc[-1] - self.df["date"].iloc[0]).days / 365.25
        if years <= 0:
            return 0.0

        return (end_value / start_value) ** (1 / years) - 1

    # -----------------------------------
    # MAX DRAWDOWN
    # -----------------------------------
    def max_drawdown(self):
        cum_max = self.df["equity"].cummax()
        drawdown = (self.df["equity"] - cum_max) / cum_max
        return drawdown.min()

    # -----------------------------------
    # VOLATILITY (Annualized)
    # -----------------------------------
    def volatility(self):
        return self.df["returns"].std() * np.sqrt(252)

    # -----------------------------------
    # SHARPE RATIO
    # -----------------------------------
    def sharpe(self, risk_free_rate=0.0):
        excess_returns = self.df["returns"] - risk_free_rate / 252
        vol = self.volatility()
        if vol == 0:
            return 0.0
        return excess_returns.mean() / self.df["returns"].std() * np.sqrt(252)

    # -----------------------------------
    # SUMMARY
    # -----------------------------------
    def summary(self):
        return {
            "CAGR": round(self.cagr() * 100, 2),
            "Max Drawdown (%)": round(self.max_drawdown() * 100, 2),
            "Volatility (%)": round(self.volatility() * 100, 2),
            "Sharpe": round(self.sharpe(), 2)
        }
