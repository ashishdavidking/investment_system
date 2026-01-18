import pandas as pd
from database.db_manager import DBManager
from config.settings import MAX_POSITION_WEIGHT, MAX_SECTOR_WEIGHT


class PortfolioBuilder:
    def __init__(self, db: DBManager):
        self.db = db

    def build(self):
        query = """
        SELECT
            s.stock_id,
            s.symbol,
            s.sector,
            sg.signal,
            sg.conviction
        FROM signals sg
        JOIN stocks s ON sg.stock_id = s.stock_id
        """

        df = self.db.read_df(query)
        if df.empty:
            return pd.DataFrame()

        # -----------------------------
        # FILTER BUY/HOLD ONLY
        # -----------------------------
        df = df[df.signal.isin(["BUY", "HOLD"])]

        if df.empty:
            return pd.DataFrame()

        # -----------------------------
        # RAW WEIGHTS (Conviction-based)
        # -----------------------------
        df["raw_weight"] = df.conviction / df.conviction.sum()

        # -----------------------------
        # CAP POSITION SIZE
        # -----------------------------
        df["weight"] = df.raw_weight.clip(upper=MAX_POSITION_WEIGHT)

        # -----------------------------
        # SECTOR CAPS
        # -----------------------------
        df["sector_weight"] = df.groupby("sector")["weight"].transform("sum")

        df.loc[df.sector_weight > MAX_SECTOR_WEIGHT, "weight"] *= (
            MAX_SECTOR_WEIGHT / df.sector_weight
        )

        # -----------------------------
        # NORMALIZE TO < 1 (Cash leftover)
        # -----------------------------
        total_weight = df.weight.sum()
        cash_weight = 1 - total_weight

        portfolio = df[["symbol", "sector", "weight"]].copy()
        portfolio["cash"] = cash_weight

        return portfolio
