import yfinance as yf
import pandas as pd
from database.db_manager import DBManager


class FundamentalIngestor:
    def __init__(self, db: DBManager):
        self.db = db

    # -----------------------------------
    # HELPERS
    # -----------------------------------
    def get_stock_id(self, symbol):
        q = f"""
        SELECT stock_id FROM stocks
        WHERE symbol = '{symbol}'
        """
        res = self.db.read_df(q)
        return None if res.empty else int(res.iloc[0]["stock_id"])

    def _safe_col(self, df, col_names):
        """Return first matching column or None"""
        for c in col_names:
            if c in df.columns:
                return df[c]
        return None

    # -----------------------------------
    # FUNDAMENTAL INGESTION
    # -----------------------------------
    def ingest_fundamentals(self, symbol):
        stock_id = self.get_stock_id(symbol)
        if stock_id is None:
            raise ValueError(f"{symbol} not found in stock master")

        ticker = yf.Ticker(symbol)

        # -------------------------------
        # FETCH STATEMENTS
        # -------------------------------
        income = ticker.financials
        balance = ticker.balance_sheet
        cashflow = ticker.cashflow

        if income is None or income.empty:
            return

        income = income.T.reset_index()
        balance = balance.T.reset_index() if balance is not None else pd.DataFrame()
        cashflow = cashflow.T.reset_index() if cashflow is not None else pd.DataFrame()

        income.columns = [c.lower() for c in income.columns]
        balance.columns = [c.lower() for c in balance.columns]
        cashflow.columns = [c.lower() for c in cashflow.columns]

        # -------------------------------
        # MERGE STATEMENTS
        # -------------------------------
        df = income.merge(balance, on="index", how="left")
        df = df.merge(cashflow, on="index", how="left")
        df.rename(columns={"index": "date"}, inplace=True)

        # -------------------------------
        # SAFE COLUMN RESOLUTION
        # -------------------------------
        revenue = self._safe_col(df, ["total revenue", "revenue"])
        net_income = self._safe_col(df, ["net income"])
        cfo = self._safe_col(
            df,
            ["total cash from operating activities", "operating cash flow"]
        )
        capex = self._safe_col(
            df,
            ["capital expenditures", "capital expenditure"]
        )
        assets = self._safe_col(df, ["total assets"])
        liabilities = self._safe_col(
            df, ["total liabilities net minority interest", "total liabilities"]
        )
        debt = self._safe_col(df, ["total debt", "long term debt"])
        equity = self._safe_col(df, ["total stockholder equity"])

        # -------------------------------
        # COMPUTE FCF SAFELY
        # -------------------------------
        if cfo is not None and capex is not None:
            fcf = cfo - capex
        else:
            fcf = None

        fundamentals_df = pd.DataFrame({
            "stock_id": stock_id,
            "date": pd.to_datetime(df["date"]).dt.date,
            "revenue": revenue,
            "net_income": net_income,
            "operating_cash_flow": cfo,
            "free_cash_flow": fcf,
            "total_assets": assets,
            "total_liabilities": liabilities,
            "debt": debt,
            "equity": equity
        })

        fundamentals_df = fundamentals_df.dropna(subset=["date"])

        # -------------------------------
        # DEDUPLICATION
        # -------------------------------
        existing = self.db.read_df(
            f"""
            SELECT date FROM fundamentals
            WHERE stock_id = {stock_id}
            """
        )

        if not existing.empty:
            fundamentals_df = fundamentals_df[
                ~fundamentals_df["date"].isin(existing["date"])
            ]

        if not fundamentals_df.empty:
            self.db.write_df(fundamentals_df, "fundamentals")

    # -----------------------------------
    # BULK INGEST
    # -----------------------------------
    def ingest_bulk(self, symbols):
        for sym in symbols:
            print(f"📥 Fetching fundamentals for {sym}")
            try:
                self.ingest_fundamentals(sym)
            except Exception as e:
                print(f"⚠️ Skipped {sym}: {e}")
