import pandas as pd
from database.db_manager import DBManager



class HistoricalSignalEngine:
    def __init__(self, db: DBManager):
        self.db = db

    def run(self, start_date="2016-01-01"):
        dates = self.db.read_df(f"""
            SELECT DISTINCT date
            FROM prices
            WHERE date >= '{start_date}'
            ORDER BY date
        """)

        dates["date"] = pd.to_datetime(dates["date"])
        dates = dates[
            (dates["date"].dt.month.isin([1, 4, 7, 10])) &
            (dates["date"].dt.day <= 5)
        ]

        for d in dates["date"]:
            self.generate_for_date(d.strftime("%Y-%m-%d"))

    def generate_for_date(self, as_of_date):
        query = f"""
        SELECT
            s.stock_id,
            s.symbol,
            s.sector,
            sec.cycle_stage,
            i.roe,
            i.roce,
            i.debt_to_equity,
            i.pe_ratio,
            i.fcf_yield
        FROM stocks s

        JOIN (
            SELECT i1.*
            FROM indicators i1
            WHERE i1.date = (
                SELECT MAX(i2.date)
                FROM indicators i2
                WHERE i2.stock_id = i1.stock_id
                  AND i2.date <= '{as_of_date}'
            )
        ) i ON s.stock_id = i.stock_id

        LEFT JOIN sectors sec
          ON s.sector = sec.sector_name
         AND sec.date = '{as_of_date}'
        """

        df = self.db.read_df(query)
        if df.empty:
            return

        rows = []

        for _, r in df.iterrows():
            conviction = 0.0

            if r.cycle_stage in ["early", "mid"]:
                conviction += 0.30
            if r.roce is not None and r.roce >= 0.15:
                conviction += 0.25
            if r.roe is not None and r.roe >= 0.15:
                conviction += 0.15
            if r.debt_to_equity is not None and r.debt_to_equity <= 1:
                conviction += 0.10
            if r.fcf_yield is not None and r.fcf_yield > 0:
                conviction += 0.10

            conviction = min(max(conviction, 0), 1)

            if conviction >= 0.65:
                signal = "BUY"
            elif conviction >= 0.45:
                signal = "HOLD"
            elif conviction >= 0.25:
                signal = "REDUCE"
            else:
                signal = "AVOID"

            rows.append({
                "stock_id": r.stock_id,
                "date": as_of_date,
                "signal": signal,
                "conviction": conviction,
                "rationale": "Quarterly fundamental signal (PIT)"
            })

        self.db.insert_or_replace("signals", rows)
