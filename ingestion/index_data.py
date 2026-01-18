import yfinance as yf
import pandas as pd


class IndexDataIngestor:
    def __init__(self, db):
        self.db = db

    def ingest_nifty(self, start="2005-01-01"):
        print("📥 Fetching NIFTY index data...")

        df = yf.download("^NSEI", start=start, progress=False)

        if df.empty:
            raise RuntimeError("Failed to fetch NIFTY data")

        df = df.reset_index()
        df = df[["Date", "Close"]]
        df.columns = ["date", "close"]
        df["symbol"] = "NIFTY"

        self.db.write_df(df, "index_prices")

        print("✅ NIFTY index data ingested")
