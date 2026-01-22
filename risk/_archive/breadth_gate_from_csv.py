"""
Gate 1 — Breadth (CSV-driven)

Purpose:
- Determine if market participation is broad enough
- Uses Moneycontrol-style index CSV
- Binary output only (PASS / FAIL)

This file is PRODUCTION CODE.
"""

import pandas as pd
from pathlib import Path
from database.db_manager import DBManager
from config.settings import DB_PATH


# --------------------------------------------------
# Configuration (LOCKED)
# --------------------------------------------------
MIN_OUTPERFORMERS = 2
BENCHMARK_KEY = "NIFTY"
MID_SMALL_KEYS = ["MIDCAP", "SMALLCAP"]


# --------------------------------------------------
# Helpers
# --------------------------------------------------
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


# --------------------------------------------------
# Core Logic
# --------------------------------------------------
def compute_breadth_from_csv(as_of_date: str):
    base_dir = Path(__file__).resolve().parent
    csv_path = base_dir / "indices.csv"

    df = pd.read_csv(csv_path)

    # Normalize column names (Moneycontrol style)
    df.columns = (
        df.columns
          .str.replace("\n", "", regex=False)
          .str.strip()
          .str.upper()
    )

    # Required columns check
    required = {"INDEX", "CURRENT", "PREV. CLOSE"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    # Clean numeric fields
    df["CURRENT"] = to_float(df["CURRENT"])
    df["PREV. CLOSE"] = to_float(df["PREV. CLOSE"])
    df = df.dropna(subset=["CURRENT", "PREV. CLOSE"])

    # Normalize index names
    df["INDEX_NAME"] = df["INDEX"].apply(normalize_name)

    # Compute daily return
    df["RET"] = (df["CURRENT"] - df["PREV. CLOSE"]) / df["PREV. CLOSE"]

    # --------------------------------------------------
    # Benchmark (NIFTY)
    # --------------------------------------------------
    benchmark = df[df["INDEX_NAME"].str.contains(BENCHMARK_KEY)]
    if benchmark.empty:
        raise ValueError("Benchmark index (NIFTY) not found in CSV")

    nifty_ret = benchmark.iloc[0]["RET"]

    # --------------------------------------------------
    # Breadth Conditions
    # --------------------------------------------------

    # 1. Non-NIFTY outperformers
    non_benchmark = df[~df["INDEX_NAME"].str.contains(BENCHMARK_KEY)]
    outperformers = (non_benchmark["RET"] > nifty_ret).sum()
    cond_outperform = outperformers >= MIN_OUTPERFORMERS

    # 2. Mid / Small cap participation
    mc_ok = False
    for key in MID_SMALL_KEYS:
        rows = df[df["INDEX_NAME"].str.contains(key)]
        if not rows.empty and (rows["RET"] > nifty_ret).any():
            mc_ok = True
            break

    # 3. Net breadth (winners > losers)
    winners = (df["RET"] > nifty_ret).sum()
    losers = (df["RET"] <= nifty_ret).sum()
    breadth_ok = winners > losers

    breadth_pass = cond_outperform and mc_ok and breadth_ok

    # --------------------------------------------------
    # Persist to alpha_gates_daily
    # --------------------------------------------------
    db = DBManager(DB_PATH)
    db.insert_or_replace(
        "alpha_gates_daily",
        [{
            "date": as_of_date,
            "breadth_pass": int(breadth_pass),
            "expansion_pass": 0,
            "coherence_pass": 0,
            "fail_override": 0
        }]
    )
    db.close()

    print(f"[Breadth Gate] {as_of_date} → {'PASS' if breadth_pass else 'FAIL'}")


# --------------------------------------------------
# Entry Point
# --------------------------------------------------
if __name__ == "__main__":
    compute_breadth_from_csv("2026-01-21")
