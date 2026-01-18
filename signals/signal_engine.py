##signals_engine.py##


import pandas as pd
from database.db_manager import DBManager


class SignalEngine:
    def __init__(self, db: DBManager):
        self.db = db

    def generate(self):
        today = pd.Timestamp.today().strftime("%Y-%m-%d")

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
            i.fcf_yield
        FROM stocks s
        JOIN indicators i ON s.stock_id = i.stock_id
        LEFT JOIN sectors sec ON s.sector = sec.sector_name
        """

        df = self.db.read_df(query)
        if df.empty:
            return

        rows = []

        for _, r in df.iterrows():
            conviction = 0.0
            reasons = []

            # -----------------------------
            # SECTOR
            # -----------------------------
            if r.cycle_stage == "early":
                conviction += 0.30
                reasons.append("Sector early")
            elif r.cycle_stage == "mid":
                conviction += 0.20
                reasons.append("Sector mid")
            elif r.cycle_stage == "late":
                conviction += 0.05
                reasons.append("Sector late")
            else:
                conviction -= 0.30
                reasons.append("Sector down")

            # -----------------------------
            # QUALITY
            # -----------------------------
            if r.roce and r.roce >= 0.15:
                conviction += 0.25
                reasons.append("Strong ROCE")

            if r.roe and r.roe >= 0.15:
                conviction += 0.15
                reasons.append("Healthy ROE")

            if r.debt_to_equity is not None and r.debt_to_equity <= 1:
                conviction += 0.10
                reasons.append("Low leverage")

            # -----------------------------
            # VALUATION
            # -----------------------------
            if r.fcf_yield and r.fcf_yield > 0:
                conviction += 0.10
                reasons.append("Positive FCF")

            if r.pe_ratio and r.pe_ratio < 30:
                conviction += 0.10
                reasons.append("Reasonable PE")

            conviction = max(0, min(conviction, 1))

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
                "date": today,
                "signal": signal,
                "conviction": conviction,
                "rationale": "; ".join(reasons)
            })

        # 🔴 THE ONLY CORRECT WRITE METHOD
        self.db.insert_or_replace("signals", rows)
