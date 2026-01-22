import pandas as pd
from database.db_manager import DBManager



class HistoricalSignalEngine:
    def __init__(self, db: DBManager):
        self.db = db

    # --------------------------------------------------
    # Run historical signal generation
    # --------------------------------------------------
    def run(self, start_date="2016-01-01"):

        dates = self.db.read_df(f"""
            SELECT DISTINCT date
            FROM prices
            WHERE date >= '{start_date}'
            ORDER BY date
        """)

        # 🔑 FIX 1: robust mixed datetime parsing
        dates["date"] = pd.to_datetime(
            dates["date"],
            format="mixed",
            errors="coerce"
        )
        dates = dates.dropna(subset=["date"])

        # Quarterly rebalance (fund-grade)
        dates = dates[dates["date"].dt.month.isin([1, 4, 7, 10])]
        dates = dates[dates["date"].dt.day <= 5]

        for _, row in dates.iterrows():
            self.generate_for_date(row.date.strftime("%Y-%m-%d"))

    # --------------------------------------------------
    # Generate signals for one rebalance date
    # --------------------------------------------------
    def generate_for_date(self, as_of_date: str):

        query = """
        SELECT
            s.stock_id,
            s.sector,
            sec.cycle_stage,
            i.roe,
            i.roce,
            i.debt_to_equity,
            i.fcf_yield
        FROM stocks s
        JOIN indicators i
            ON s.stock_id = i.stock_id
        LEFT JOIN sectors sec
            ON s.sector = sec.sector_name
        """

        df = self.db.read_df(query)
        if df.empty:
            return

        # ----------------------------
        # VECTORISED CONVICTION LOGIC
        # ----------------------------
        df["conviction"] = 0.0

        df.loc[df["cycle_stage"] == "EXPANSION", "conviction"] += 0.30
        df.loc[df["roce"] >= 0.15, "conviction"] += 0.25
        df.loc[df["roe"] >= 0.15, "conviction"] += 0.15
        df.loc[df["debt_to_equity"] <= 1, "conviction"] += 0.10
        df.loc[df["fcf_yield"] > 0, "conviction"] += 0.10

        df["conviction"] = df["conviction"].clip(0, 1)

        # ----------------------------
        # SIGNAL MAPPING (vectorized)
        # ----------------------------
        df["signal"] = "AVOID"
        df.loc[df["conviction"] >= 0.25, "signal"] = "REDUCE"
        df.loc[df["conviction"] >= 0.45, "signal"] = "HOLD"
        df.loc[df["conviction"] >= 0.65, "signal"] = "BUY"

        df["date"] = as_of_date
        df["rationale"] = "Quarterly fundamental + sector regime signal"

        # ----------------------------
        # WRITE TO DB (FAST)
        # ----------------------------
        out = df[["stock_id", "date", "signal", "conviction", "rationale"]]
        self.db.insert_or_replace("signals", out)
