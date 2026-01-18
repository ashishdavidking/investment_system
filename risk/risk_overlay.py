import pandas as pd


class RiskOverlay:
    def __init__(self, db):
        self.db = db

    def market_risk_multiplier(self, date):
        """
        Market trend filter using NIFTY 200 DMA
        """
        query = f"""
        SELECT date, close
        FROM index_prices
        WHERE symbol = 'NIFTY'
          AND date <= '{date}'
        ORDER BY date
        """

        df = self.db.read_df(query)

        if len(df) < 200:
            return 1.0  # insufficient data → stay invested

        df["dma200"] = df["close"].rolling(200).mean()

        latest = df.iloc[-1]

        if latest.close >= latest.dma200:
            return 1.0
        else:
            return 0.5



    def drawdown_multiplier(self, equity_curve, current_date):
        """
        Capital scaling based on portfolio drawdown
        """
        if not equity_curve:
            return 1.0

        df = pd.DataFrame(equity_curve)

        df["date"] = pd.to_datetime(df["date"])
        df = df[df["date"] <= pd.to_datetime(current_date)]

        if df.empty:
            return 1.0

        peak = df["equity"].cummax()
        dd = (df["equity"] - peak) / peak

        current_dd = dd.iloc[-1]

        if current_dd <= -0.25:
            return 0.3
        elif current_dd <= -0.15:
            return 0.5
        else:
            return 1.0


    def total_risk_multiplier(self, date, equity_curve):
        """
        Combined risk multiplier
        """
        mkt = self.market_risk_multiplier(date)
        dd = self.drawdown_multiplier(equity_curve, date)

        return min(mkt, dd)
