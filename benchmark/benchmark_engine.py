import pandas as pd
import numpy as np


class BenchmarkEngine:
    def __init__(self, db, benchmark_symbol="NIFTY", freq="D", risk_free_rate=0.0):
        """
        freq: D = daily, M = monthly, Q = quarterly
        risk_free_rate: annualized (e.g. 0.06 for 6%)
        """
        self.db = db
        self.symbol = benchmark_symbol
        self.freq = freq
        self.rf = risk_free_rate
        self.ann_factor = {"D": 252, "M": 12, "Q": 4}[freq]
    def _rolling_window(self):
    if self.freq == "D":
        return 252
    elif self.freq == "M":
        return 12
    elif self.freq == "Q":
        return 12

    # -----------------------------------
    # Portfolio returns (resampled)
    # -----------------------------------
    def _portfolio_returns(self, equity_curve):
        df = pd.DataFrame(equity_curve).copy()
        df["date"] = pd.to_datetime(df["date"])
        df = df.sort_values("date").set_index("date")

        returns = df["equity"].pct_change().dropna()

        if self.freq != "D":
            returns = (1 + returns).resample(self.freq).prod() - 1

        return returns.rename("ret_p")

    # -----------------------------------
    # Benchmark returns (resampled)
    # -----------------------------------
    def _benchmark_returns(self, start_date):
        df = self.db.read_df(f"""
            SELECT date, close
            FROM index_prices
            WHERE symbol = '{self.symbol}'
              AND date >= '{start_date}'
            ORDER BY date
        """)
        df["date"] = pd.to_datetime(df["date"])
        df = df.set_index("date").sort_index()

        returns = df["close"].pct_change().dropna()

        if self.freq != "D":
            returns = (1 + returns).resample(self.freq).prod() - 1

        return returns.rename("ret_m")

    # -----------------------------------
    # Compare portfolio vs benchmark
    # -----------------------------------
    def compare(self, equity_curve):
        port = self._portfolio_returns(equity_curve)
        bench = self._benchmark_returns(port.index.min())

        df = pd.concat([port, bench], axis=1).dropna()

        if len(df) < self.ann_factor:
            raise ValueError("Not enough data points for benchmark comparison")

        cov = np.cov(df.ret_p, df.ret_m, ddof=0)[0, 1]
        var_m = np.var(df.ret_m, ddof=0)

        beta = cov / var_m if var_m != 0 else 0.0

        rf_period = self.rf / self.ann_factor
        alpha_period = df.ret_p.mean() - (
            rf_period + beta * (df.ret_m.mean() - rf_period)
        )

        return {
            "Benchmark": self.symbol,
            "Frequency": self.freq,
            "Beta": round(beta, 2),
            "Annual Alpha (%)": round(alpha_period * self.ann_factor * 100, 2),
            "Correlation": round(df.ret_p.corr(df.ret_m), 2)
        }
    def rolling_alpha_beta(self, equity_curve):
    """
    Returns DataFrame with rolling beta and annualized alpha
    """

    port = self._portfolio_returns(equity_curve)
    bench = self._benchmark_returns(port.index.min())

    df = pd.concat([port, bench], axis=1).dropna()
    window = self._rolling_window()

    if len(df) < window:
        raise ValueError("Not enough data for rolling alpha/beta")

    betas = []
    alphas = []
    dates = []

    rf_period = self.rf / self.ann_factor

    for i in range(window, len(df)):
        slice_df = df.iloc[i - window:i]

        cov = np.cov(
            slice_df.ret_p,
            slice_df.ret_m,
            ddof=0
        )[0, 1]

        var_m = np.var(slice_df.ret_m, ddof=0)
        beta = cov / var_m if var_m != 0 else 0.0

        alpha_period = slice_df.ret_p.mean() - (
            rf_period + beta * (slice_df.ret_m.mean() - rf_period)
        )

        betas.append(beta)
        alphas.append(alpha_period * self.ann_factor)  # annualized
        dates.append(df.index[i])

    return pd.DataFrame({
        "date": dates,
        "rolling_beta": betas,
        "rolling_alpha": alphas
    })
