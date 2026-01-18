import time
import pandas as pd
import yfinance as yf
from datetime import datetime
from database.db_manager import DBManager


class PriceIngestor:
    def __init__(self, sleep=1.0, lookback_years=15):
        self.db = DBManager()
        self.sleep = sleep
        self.lookback_years = lookback_years

    def ingest_all(self):
        stocks = self.db.read_df("""
            SELECT stock_id, symbol
            FROM stocks
            ORDER BY stock_id
        """)

        print(f"📥 Starting price ingestion for {len(stocks)} stocks")

        for _, row in stocks.iterrows():
            self.ingest_symbol(row.stock_id, row.symbol)
            time.sleep(self.sleep)

        print("✅ Price ingestion complete")

    def ingest_symbol(self, stock_id, symbol):
        try:
            print(f"📊 Fetching prices: {symbol}")

            start = f"{datetime.now().year - self.lookback_years}-01-01"

            df = yf.download(
                symbol,
                start=start,
                progress=False,
                auto_adjust=False
            )

            if df.empty:
                print(f"⚠️ No data for {symbol}")
                return

            df = df.reset_index()

            price_df = pd.DataFrame({
                "stock_id": stock_id,
                "date": df["Date"].dt.date,
                "open": df["Open"].astype(float).squeeze(),
                "high": df["High"].astype(float).squeeze(),
                "low": df["Low"].astype(float).squeeze(),
                "close": df["Close"].astype(float).squeeze(),
                "volume": df["Volume"].astype(float).squeeze()
            })

            self.db.write_df(price_df, "prices")

        except Exception as e:
            print(f"❌ Failed {symbol}: {e}")
