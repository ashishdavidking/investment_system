import pandas as pd
from database.db_manager import DBManager
from config.settings import DB_PATH

START_DATE = "2025-01-01"
REGIME_SYMBOLS = ["NIFTY","BANKNIFTY","AUTO","FMCG","IT","PSUBANK"]
COHERENCE_THRESHOLD = 0.8

def compute_coherence_gate():
    db = DBManager(DB_PATH)

    query = f"""
    SELECT date, symbol, close
    FROM index_prices
    WHERE date >= '{START_DATE}'
      AND symbol IN ({",".join("'" + s + "'" for s in REGIME_SYMBOLS)})
    """
    df = db.read_df(query)
    df["date"] = pd.to_datetime(df["date"], format="mixed")

    df = (
        df.sort_values("date")
          .drop_duplicates(subset=["date","symbol"], keep="last")
          .sort_values(["symbol","date"])
    )

    df["ret"] = df.groupby("symbol")["close"].pct_change()
    df = df.dropna()

    pivot = df.pivot(index="date", columns="symbol", values="ret")
    nifty_dir = pivot["NIFTY"] > 0

    coherence_ratio = ((pivot > 0).eq(nifty_dir, axis=0)).sum(axis=1) / pivot.count(axis=1)
    coherence_pass = (coherence_ratio >= COHERENCE_THRESHOLD).astype(int)

    rows = [
        {
            "date": d.date().isoformat(),
            "coherence_pass": int(p)
        }
        for d, p in coherence_pass.items()
    ]

    db.insert_or_replace("alpha_gates_daily", rows)
    db.close()

    print(f"[Coherence Gate] Days processed: {len(rows)}")

if __name__ == "__main__":
    compute_coherence_gate()
