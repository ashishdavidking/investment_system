import pandas as pd
import numpy as np
from database.db_manager import DBManager


class SectorCycleEngine:
    def __init__(self, db: DBManager):
        self.db = db

    def _sector_prices(self, sector):
        q = f"""
        SELECT p.date, AVG(p.close) as sector_price
        FROM prices p
        JOIN stocks s ON p.stock_id = s.stock_id
        WHERE s.sector = '{sector}'
        GROUP BY p.date
        ORDER BY p.date
        """
        return self.db.read_df(q)

    def classify_cycle(self, sector):
        df = self._sector_prices(sector)
        if df.empty or len(df) < 200:
            return None

        df["ma_50"] = df["sector_price"].rolling(50).mean()
        df["ma_200"] = df["sector_price"].rolling(200).mean()

        latest = df.iloc[-1]

        if latest.sector_price > latest.ma_50 > latest.ma_200:
            return "early" if df["sector_price"].pct_change(60).iloc[-1] > 0.10 else "mid"

        if latest.sector_price < latest.ma_200:
            return "down"

        return "late"

    def update_sector_state(self, sector):
        stage = self.classify_cycle(sector)

        if stage is None:
            return

        df = pd.DataFrame([{
            "sector_name": sector,
            "cycle_stage": stage,
            "sentiment_score": None,
            "last_updated": pd.Timestamp.today()
        }])

        self.db.write_df(df, "sectors")
