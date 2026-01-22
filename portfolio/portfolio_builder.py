import pandas as pd
from database.db_manager import DBManager

from config.settings import (
    TOP_N,
    MAX_POSITION_WEIGHT,
    MAX_SECTOR_WEIGHT
)


class PortfolioBuilder:
    def __init__(self, db: DBManager):
        self.db = db

    def build(self, as_of_date: str) -> pd.DataFrame:
        """
        Build conviction-weighted Top-N portfolio as of a given date.
        Cash is allowed by design.
        """

        # -------------------------------------------------
        # 1️⃣ FETCH LATEST SIGNAL PER STOCK (PIT-SAFE)
        # -------------------------------------------------
        query = f"""
        SELECT
            s.stock_id,
            s.symbol,
            s.sector,
            sg.signal,
            sg.conviction
        FROM stocks s
        JOIN (
            SELECT sg1.*
            FROM signals sg1
            WHERE sg1.date = (
                SELECT MAX(sg2.date)
                FROM signals sg2
                WHERE sg2.stock_id = sg1.stock_id
                  AND sg2.date <= '{as_of_date}'
            )
        ) sg
          ON sg.stock_id = s.stock_id
        """

        df = self.db.read_df(query)

        if df is None or df.empty:
            return pd.DataFrame(columns=["symbol", "sector", "weight"])

        # -------------------------------------------------
        # 2️⃣ SIGNAL FILTER
        # -------------------------------------------------
        df = df[df["signal"].isin(["BUY", "HOLD", "REDUCE"])].copy()
        if df.empty:
            return pd.DataFrame(columns=["symbol", "sector", "weight"])

        # -------------------------------------------------
        # 3️⃣ CONVICTION ADJUSTMENT BY SIGNAL
        # -------------------------------------------------
        df["conviction"] = pd.to_numeric(df["conviction"], errors="coerce")

        signal_multiplier = {
            "BUY": 1.0,
            "HOLD": 0.6,
            "REDUCE": 0.3
        }

        df["adj_conviction"] = (
            df["conviction"] * df["signal"].map(signal_multiplier)
        )

        df = df.dropna(subset=["adj_conviction"])
        if df.empty:
            return pd.DataFrame(columns=["symbol", "sector", "weight"])

        # -------------------------------------------------
        # 4️⃣ TOP-N SELECTION (CORE + FILLERS)
        # -------------------------------------------------
        # Rank ALL eligible stocks
        df = df.sort_values("adj_conviction", ascending=False)

        # Take true Top-N
        df = df.head(TOP_N).reset_index(drop=True)


        # df = selected.reset_index(drop=True)
        # if df.empty:
        #     return pd.DataFrame(columns=["symbol", "sector", "weight"])

        # -------------------------------------------------
        # 5️⃣ SLEEVE ALLOCATION (CORE vs FILLER)
        # -------------------------------------------------
        CORE_EXPOSURE = 1.00
        FILLER_EXPOSURE = 0.30

        core = df[df["signal"].isin(["BUY", "HOLD"])].copy()
        fillers = df[df["signal"] == "REDUCE"].copy()

        if not core.empty:
            core["weight"] = (
                core["adj_conviction"] /
                core["adj_conviction"].sum()
            ) * CORE_EXPOSURE

        if not fillers.empty:
            fillers["weight"] = (
                fillers["adj_conviction"] /
                fillers["adj_conviction"].sum()
            ) * FILLER_EXPOSURE

        df = pd.concat([core, fillers])

        # -------------------------------------------------
        # 6️⃣ SECTOR CAPS (FIRST)
        # -------------------------------------------------
        sector_sum = df.groupby("sector")["weight"].transform("sum")

        df.loc[sector_sum > MAX_SECTOR_WEIGHT, "weight"] *= (
            MAX_SECTOR_WEIGHT / sector_sum
        )

        # -------------------------------------------------
        # 7️⃣ POSITION CAPS (SECOND)
        # -------------------------------------------------
        df["weight"] = df["weight"].clip(upper=MAX_POSITION_WEIGHT)

        # ❗ NO FINAL NORMALIZATION
        # Remaining weight = cash (intentional)

        return df[["symbol", "sector", "weight"]]
