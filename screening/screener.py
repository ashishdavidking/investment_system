import pandas as pd
from investment_system.database.db_manager import DBManager


class StockScreener:
    def __init__(self, db: DBManager):
        self.db = db

    def run(self):
        query = """
        SELECT
            s.stock_id,
            s.symbol,
            s.sector,
            sec.cycle_stage,
            i.roe,
            i.roce,
            i.debt_to_equity,
            i.pe_ratio,
            i.pb_ratio,
            i.fcf_yield
        FROM stocks s
        JOIN indicators i ON s.stock_id = i.stock_id
        LEFT JOIN sectors sec ON s.sector = sec.sector_name
        """

        df = self.db.read_df(query)

        if df.empty:
            return df

        # -----------------------------
        # HARD FILTERS
        # -----------------------------
        df = df[
            (df.cycle_stage != "down") &
            (df.roce >= 0.15) &
            (df.debt_to_equity <= 1.0) &
            (df.fcf_yield > 0)
        ]

        # Avoid extreme valuations
        df = df[
            (df.pe_ratio.isna()) | (df.pe_ratio < 40)
        ]

        # -----------------------------
        # RANKING SCORE (SOFT)
        # -----------------------------
        df["score"] = (
            df.roce.rank(ascending=False) +
            df.fcf_yield.rank(ascending=False) +
            df.debt_to_equity.rank(ascending=True)
        )

        return df.sort_values("score")

