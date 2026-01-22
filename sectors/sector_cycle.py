import pandas as pd
from database.db_manager import DBManager



class SectorCycleEngine:
    def __init__(self, db: DBManager):
        self.db = db

    # --------------------------------------------------
    # Classify sector cycle using SECTOR INDEX prices
    # --------------------------------------------------
    def classify_cycle(self, sector: str, as_of_date: str):
        df = self.db.read_df(f"""
            SELECT
                date,
                close
            FROM index_prices
            WHERE symbol = '{sector}'
              AND date <= '{as_of_date}'
            ORDER BY date
        """)

        # Need enough history for MA200
        if df.empty or len(df) < 200:
            return None

        # Robust date parsing
        df["date"] = pd.to_datetime(
            df["date"],
            format="mixed",
            errors="coerce"
        )
        df = df.dropna(subset=["date"])
        df = df.sort_values("date")

        # Moving averages
        df["ma_50"] = df["close"].rolling(50).mean()
        df["ma_200"] = df["close"].rolling(200).mean()

        latest = df.iloc[-1]

        if latest["ma_50"] > latest["ma_200"]:
            return "EXPANSION"
        else:
            return "CONTRACTION"

    # --------------------------------------------------
    # Update CURRENT sector state (state table)
    # --------------------------------------------------
    def update_sector_state(self, sector: str, as_of_date: str):
        stage = self.classify_cycle(sector, as_of_date)
        if stage is None:
            return

        df = pd.DataFrame([{
            "sector_name": sector,
            "cycle_stage": stage,
            "sentiment_score": None,
            "last_updated": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S")
        }])

        self.db.insert_or_replace("sectors", df)
