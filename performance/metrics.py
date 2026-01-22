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
    # MAX DRAWDOWN (positive magnitude)
    # -----------------------------------
    def max_drawdown(self):
        cum_max = self.df["equity"].cummax()
        drawdown = (self.df["equity"] - cum_max) / cum_max
        return abs(drawdown.min())

    # -----------------------------------
    # VOLATILITY (Annualized)
    # -----------------------------------
    def volatility(self):
        return self.df["returns"].std(ddof=0) * np.sqrt(252)

    # -----------------------------------
    # SHARPE RATIO (Correct)
    # -----------------------------------
    def sharpe(self, risk_free_rate=0.0):
        daily_rf = risk_free_rate / 252
        excess_returns = self.df["returns"] - daily_rf

        std = self.df["returns"].std(ddof=0)
        if std == 0:
            return 0.0

        return (excess_returns.mean() / std) * np.sqrt(252)

    # -----------------------------------
    # SORTINO RATIO (Downside Risk)
    # -----------------------------------
    def sortino(self, risk_free_rate=0.0):
        daily_rf = risk_free_rate / 252
        excess_returns = self.df["returns"] - daily_rf

        downside = excess_returns[excess_returns < 0]
        if len(downside) == 0:
            return 0.0

        downside_std = downside.std(ddof=0)
        if downside_std == 0:
            return 0.0

        return (excess_returns.mean() / downside_std) * np.sqrt(252)

    # -----------------------------------
    # SUMMARY
    # -----------------------------------
    def summary(self):
        return {
            "CAGR (%)": round(self.cagr() * 100, 2),
            "Max Drawdown (%)": round(self.max_drawdown() * 100, 2),
            "Volatility (%)": round(self.volatility() * 100, 2),
            "Sharpe": round(self.sharpe(), 2),
            "Sortino": round(self.sortino(), 2)
        }
