import pandas as pd
import numpy as np


class BenchmarkEngine:
    def __init__(self, db, freq="Q"):
        """
        freq: D = daily, M = monthly, Q = quarterly
        """
        self.db = db
        self.freq = freq
        self.ann_factor = {"D": 252, "M": 12, "Q": 4}[freq]

    def _portfolio_returns(self, equity_curve):
        df = pd.DataFrame(equity_curve).copy()
        df["date"] = pd.to_datetime(df["date"])
        df = df.sort_values("date")
        df["ret"] = df["equity"].pct_change()
        return df.dropna()[["date", "ret"]]

    def _benchmark_returns(self, start_date):
        df = self.db.read_df(f"""
            SELECT date, close
            FROM index_prices
            WHERE symbol = 'NIFTY'
              AND date >= '{start_date}'
            ORDER BY date
        """)
        df["date"] = pd.to_datetime(df["date"])
        df["ret"] = df["close"].pct_change()
        return df.dropna()[["date", "ret"]]

    def compare(self, equity_curve):
        port = self._portfolio_returns(equity_curve)
        bench = self._benchmark_returns(port["date"].min())

        df = port.merge(bench, on="date", suffixes=("_p", "_m"))

        if len(df) < 12:
            raise ValueError("Not enough data points for benchmark comparison")

        beta = np.cov(df.ret_p, df.ret_m)[0, 1] / np.var(df.ret_m)
        alpha = df.ret_p.mean() - beta * df.ret_m.mean()

        return {
            "Beta vs NIFTY": round(beta, 2),
            "Annual Alpha (%)": round(alpha * self.ann_factor * 100, 2),
            "Correlation": round(df.ret_p.corr(df.ret_m), 2)
        }
