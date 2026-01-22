"""
Breadth Gate — Historical Backfill

Runs Breadth Gate across historical daily index CSVs
and populates alpha_gates_daily.
"""

import pandas as pd
from pathlib import Path
from database.db_manager import DBManager
from config.settings import DB_PATH

# -----------------------------
# CONFIG (LOCKED)
# -----------------------------
DATA_DIR = Path("data/indices")
MIN_OUTPERFORMERS = 2
BENCHMARK_KEY = "NIFTY"
MID_SMALL_KEYS = ["MIDCAP", "SMALLCAP"]


# -----------------------------
# Helpers (same as single-day)
# -----------------------------
def normalize_name(name: str) -> str:
    return (
        name.upper()
        .replace("&", "AND")
        .replace("-", " ")
        .replace("_", " ")
        .strip()
    )


def to_float(series: pd.Series) -> pd.Series:
    return (
        series.astype(str)
        .str.replace(",", "", regex=False)
        .str.strip()
        .replace({"": None, "-": None})
        .astype(float)
    )


def compute_breadth_from_df(df: pd.DataFrame) -> bool:
    df.columns = (
        df.columns
          .str.replace("\n", "", regex=False)
          .str.strip()
          .str.upper()
    )

    df["CURRENT"] = to_float(df["CURRENT"])
    df["PREV. CLOSE"] = to_float(df["PREV. CLOSE"])
    df = df.dropna(subset=["CURRENT", "PREV. CLOSE"])

    df["INDEX_NAME"] = df["INDEX"].apply(normalize_name)
    df["RET"] = (df["CURRENT"] - df["PREV. CLOSE"]) / df["PREV. CLOSE"]

    benchmark = df[df["INDEX_NAME"].str.contains(BENCHMARK_KEY)]
    if benchmark.empty:
        return False

    nifty_ret = benchmark.iloc[0]["RET"]

    non_benchmark = df[~df["INDEX_NAME"].str.contains(BENCHMARK_KEY)]
    cond_outperform = (non_benchmark["RET"] > nifty_ret).sum() >= MIN_OUTPERFORMERS

    mc_ok = False
    for key in MID_SMALL_KEYS:
        rows = df[df["INDEX_NAME"].str.contains(key)]
        if not rows.empty and (rows["RET"] > nifty_ret).any():
            mc_ok = True
            break

    winners = (df["RET"] > nifty_ret).sum()
    losers = (df["RET"] <= nifty_ret).sum()

    return cond_outperform and mc_ok and (winners > losers)


# -----------------------------
# Backfill Runner
# -----------------------------
def backfill_breadth_gate():
    db = DBManager(DB_PATH)

    rows = []

    for csv_path in sorted(DATA_DIR.glob("*.csv")):
        date_str = csv_path.stem  # YYYY-MM-DD.csv → YYYY-MM-DD
        df = pd.read_csv(csv_path)

        breadth_pass = compute_breadth_from_df(df)

        rows.append({
            "date": date_str,
            "breadth_pass": int(breadth_pass),
            "expansion_pass": 0,
            "coherence_pass": 0,
            "fail_override": 0
        })

    db.insert_or_replace("alpha_gates_daily", rows)
    db.close()

    print(f"[Breadth Backfill] Processed {len(rows)} days")


if __name__ == "__main__":
    backfill_breadth_gate()
