import pandas as pd
from database.db_manager import DBManager
from config.settings import DB_PATH

START_DATE = "2025-01-01"
REGIME_SYMBOLS = ["NIFTY","BANKNIFTY","AUTO","FMCG","IT","PSUBANK"]
MA_WINDOW = 50
EXPANSION_THRESHOLD = 0.6

def compute_expansion_gate():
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

    df["ma"] = df.groupby("symbol")["close"].transform(
        lambda x: x.rolling(MA_WINDOW).mean()
    )
    df["above_ma"] = (df["close"] > df["ma"]).astype(int)

    daily = (
        df.dropna()
          .groupby("date")
          .agg(
              total=("above_ma","count"),
              above=("above_ma","sum"),
              nifty_above=("above_ma", lambda x: int(x.iloc[0]))
          )
          .reset_index()
    )

    daily["expansion_pass"] = (
        (daily["above"] / daily["total"] >= EXPANSION_THRESHOLD) &
        (daily["nifty_above"] == 1)
    ).astype(int)

    rows = [
        {
            "date": r["date"].date().isoformat(),
            "expansion_pass": int(r["expansion_pass"])
        }
        for _, r in daily.iterrows()
    ]

    db.insert_or_replace("alpha_gates_daily", rows)
    db.close()

    print(f"[Expansion Gate] Days processed: {len(rows)}")

if __name__ == "__main__":
    compute_expansion_gate()
