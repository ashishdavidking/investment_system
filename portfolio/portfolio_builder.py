import pandas as pd
from database.db_manager import DBManager
from config.settings import MAX_POSITION_WEIGHT, MAX_SECTOR_WEIGHT


class PortfolioBuilder:
    def __init__(self, db: DBManager):
        self.db = db

    def build(self,as_of_date) -> pd.DataFrame:
        query = f"""
        SELECT
            s.stock_id,
            s.symbol,
            s.sector,
            sg.signal,
            sg.conviction
        FROM signals sg
        JOIN stocks s
            ON sg.stock_id = s.stock_id
        WHERE sg.date <= '{as_of_date}'
        """

        df = self.db.read_df(query)

        # -------------------------------------------------
        # HARD GUARD
        # -------------------------------------------------
        if df is None or not isinstance(df, pd.DataFrame) or df.empty:
            return pd.DataFrame(columns=["symbol", "sector", "weight"])

        # -------------------------------------------------
        # SIGNAL FILTER
        # -------------------------------------------------
        df = df[df["signal"].isin(["BUY", "HOLD", "REDUCE"])].copy()
        if df.empty:
            return pd.DataFrame(columns=["symbol", "sector", "weight"])

        # -------------------------------------------------
        # CONVICTION (numeric + dampening)
        # -------------------------------------------------
        df["conviction"] = pd.to_numeric(df["conviction"], errors="coerce")

        signal_multiplier = {
            "BUY": 1.0,
            "HOLD": 0.6,
            "REDUCE": 0.3
        }

        df["conviction"] = df["conviction"] * df["signal"].map(signal_multiplier)
        df = df.dropna(subset=["conviction"])
        if df.empty:
            return pd.DataFrame(columns=["symbol", "sector", "weight"])

        # -------------------------------------------------
        # TOP-N WITH FILLERS
        # -------------------------------------------------
        TOP_N = 25

        core = df[df["signal"].isin(["BUY", "HOLD"])]
        fillers = df[df["signal"] == "REDUCE"]

        core = core.sort_values("conviction", ascending=False)
        fillers = fillers.sort_values("conviction", ascending=False)

        selected = core.copy()
        remaining = TOP_N - len(selected)

        if remaining > 0 and not fillers.empty:
            selected = pd.concat([selected, fillers.head(remaining)])

        df = selected.reset_index(drop=True)

        if df.empty:
            return pd.DataFrame(columns=["symbol", "sector", "weight"])

        # -------------------------------------------------
        # GROUP-LEVEL EXPOSURE ALLOCATION (KEY FIX)
        # -------------------------------------------------
        CORE_TARGET_EXPOSURE = 0.70
        FILLER_TARGET_EXPOSURE = 0.30

        core = df[df["signal"].isin(["BUY", "HOLD"])].copy()
        fillers = df[df["signal"] == "REDUCE"].copy()

        if not core.empty:
            core["weight"] = core["conviction"] / core["conviction"].sum()
            core["weight"] *= CORE_TARGET_EXPOSURE

        if not fillers.empty:
            fillers["weight"] = fillers["conviction"] / fillers["conviction"].sum()
            fillers["weight"] *= FILLER_TARGET_EXPOSURE

        df = pd.concat([core, fillers])

        # -------------------------------------------------
        # POSITION CAP (applied AFTER group allocation)
        # -------------------------------------------------
        df["weight"] = df["weight"].clip(upper=MAX_POSITION_WEIGHT)

        # -------------------------------------------------
        # SECTOR CAPS
        # -------------------------------------------------
        sector_weight = df.groupby("sector")["weight"].transform("sum")
        df.loc[sector_weight > MAX_SECTOR_WEIGHT, "weight"] *= (
            MAX_SECTOR_WEIGHT / sector_weight
        )

        # ❌ NO FINAL NORMALIZATION
        # Cash is allowed and intentional

        return df[["symbol", "sector", "weight"]]
