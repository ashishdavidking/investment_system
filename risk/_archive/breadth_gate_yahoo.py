"""
Gate 1 — Breadth (Yahoo Finance Backfill)

Downloads historical index data from Yahoo Finance
and computes Breadth Gate historically.
"""

import yfinance as yf
import pandas as pd
from database.db_manager import DBManager
from config.settings import DB_PATH

# --------------------------------------------------
# CONFIG (LOCKED)
# --------------------------------------------------
START_DATE = "2010-01-01"
MIN_OUTPERFORMERS = 2
BENCHMARK = "NIFTY"

INDEX_TICKERS = {
    "NIFTY": "^NSEI",
    "BANKNIFTY": "^NSEBANK",
    "FINNIFTY": "^CNXFIN",
    "IT": "^CNXIT",
    "FMCG": "^CNXFMCG",
    "PHARMA": "^CNXPHARMA",
    "AUTO": "^CNXAUTO",
    "METAL": "^CNXMETAL",
    "REALTY": "^CNXREALTY",
    "ENERGY": "^CNXENERGY",
    "INFRA": "^CNXINFRA",
    "MIDCAP": "^CNXMIDCAP",
    "SMALLCAP": "^CNXSMALLCAP"
}

MID_SMALL_KEYS = ["MIDCAP", "SMALLCAP"]


# --------------------------------------------------
# Download Data
# --------------------------------------------------
def download_index_data():
    frames = []

    for name, ticker in INDEX_TICKERS.items():
        df = yf.download(
            ticker,
            start=START_DATE,
            auto_adjust=True,
            progress=False
        )

        if df.empty:
            continue

        df = df[["Close"]].copy()
        df["symbol"] = name
        df = df.reset_index()[["Date", "symbol", "Close"]]
        frames.append(df)

    return pd.concat(frames, ignore_index=True)


# --------------------------------------------------
# Breadth Logic
# --------------------------------------------------
def compute_breadth_gate():
    data = download_index_data()

    data["ret"] = (
        data
        .groupby("symbol")["Close"]
        .pct_change()
    )

    data = data.dropna(subset=["ret"])

    rows = []

    for date, day in data.groupby("Date"):
        nifty = day[day["symbol"] == BENCHMARK]
        if nifty.empty:
            continue

        nifty_ret = nifty.iloc[0]["ret"]

        non_nifty = day[day["symbol"] != BENCHMARK]
        cond_outperform = (non_nifty["ret"] > nifty_ret).sum() >= MIN_OUTPERFORMERS

        mc_ok = False
        for key in MID_SMALL_KEYS:
            r = day[day["symbol"] == key]
            if not r.empty and r.iloc[0]["ret"] > nifty_ret:
                mc_ok = True
                break

        winners = (day["ret"] > nifty_ret).sum()
        losers = (day["ret"] <= nifty_ret).sum()

        breadth_pass = cond_outperform and mc_ok and (winners > losers)

        rows.append({
            "date": date.date().isoformat(),
            "breadth_pass": int(breadth_pass),
            "expansion_pass": 0,
            "coherence_pass": 0,
            "fail_override": 0
        })

    db = DBManager(DB_PATH)
    db.insert_or_replace("alpha_gates_daily", rows)
    db.close()

    print(f"[Breadth Yahoo] Processed {len(rows)} days")


if __name__ == "__main__":
    compute_breadth_gate()
