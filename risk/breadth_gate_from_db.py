import pandas as pd
from database.db_manager import DBManager
from config.settings import DB_PATH

START_DATE = "2025-01-01"
REGIME_SYMBOLS = ["NIFTY","BANKNIFTY","AUTO","FMCG","IT","PSUBANK"]
BREADTH_THRESHOLD = 0.6

def compute_breadth_gate():
    db = DBManager(DB_PATH)

    query = f"""
    SELECT date, symbol, close
    FROM index_prices
    WHERE date >= '{START_DATE}'
      AND symbol IN ({",".join("'" + s + "'" for s in REGIME_SYMBOLS)})
    ORDER BY symbol, date
    """
    df = db.read_df(query)
    df["date"] = pd.to_datetime(df["date"], format="mixed")

    df["ret"] = df.groupby("symbol")["close"].pct_change()

    daily = (
        df.dropna()
          .groupby("date")
          .agg(
              total=("ret","count"),
              positive=("ret", lambda x: (x > 0).sum())
          )
          .reset_index()
    )

    daily["breadth_pass"] = (daily["positive"] / daily["total"] >= BREADTH_THRESHOLD).astype(int)

    rows = [
        {
            "date": r["date"].date().isoformat(),
            "breadth_pass": int(r["breadth_pass"])
        }
        for _, r in daily.iterrows()
    ]

    db.insert_or_replace("alpha_gates_daily", rows)
    db.close()

    print(f"[Breadth Gate] Days processed: {len(rows)}")

if __name__ == "__main__":
    compute_breadth_gate()
