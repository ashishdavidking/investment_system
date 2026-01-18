import yfinance as yf
import pandas as pd
from database.db_manager import DBManager


class MarketDataIngestor:
    def __init__(self, db: DBManager):
        self.db = db

    # -----------------------------------
    # STOCK MASTER
    # -----------------------------------
    def add_stock_master(self, symbol, name=None, sector=None, industry=None):
        df = pd.DataFrame([{
            "symbol": symbol,
            "name": name,
            "sector": sector,
            "industry": industry
        }])

        try:
            self.db.write_df(df, "stocks")
        except Exception:
            pass  # already exists

    def get_stock_id(self, symbol):
        q = f"""
        SELECT stock_id FROM stocks
        WHERE symbol = '{symbol}'
        """
        res = self.db.read_df(q)
        return None if res.empty else int(res.iloc[0]["stock_id"])

    # -----------------------------------
    # PRICE INGESTION (SAFE)
    # -----------------------------------
    def ingest_prices(self, symbol, start="2015-01-01"):
        stock_id = self.get_stock_id(symbol)
        if stock_id is None:
            raise ValueError(f"Stock {symbol} not found in master.")

        df = yf.download(
            symbol,
            start=start,
            auto_adjust=True,
            progress=False
        )

        if df.empty:
            return

        df = df.reset_index()

        # 🔴 FORCE 1-D ARRAYS (CRITICAL)
        open_  = df["Open"].to_numpy().ravel()
        high_  = df["High"].to_numpy().ravel()
        low_   = df["Low"].to_numpy().ravel()
        close_ = df["Close"].to_numpy().ravel()
        vol_   = df["Volume"].to_numpy().ravel()

        price_df = pd.DataFrame({
            "stock_id": stock_id,
            "date": df["Date"],
            "open": open_,
            "high": high_,
            "low": low_,
            "close": close_,
            "volume": vol_
        })

        # -----------------------------------
        # DEDUPLICATION
        # -----------------------------------
        existing = self.db.read_df(
            f"""
            SELECT date FROM prices
            WHERE stock_id = {stock_id}
            """
        )

        if not existing.empty:
            price_df = price_df[
                ~price_df["date"].isin(existing["date"])
            ]

        if not price_df.empty:
            self.db.write_df(price_df, "prices")

    # -----------------------------------
    # BULK INGEST
    # -----------------------------------
    def ingest_bulk(self, symbols):
        for sym in symbols:
            print(f"📥 Fetching prices for {sym}")
            self.ingest_prices(sym)
