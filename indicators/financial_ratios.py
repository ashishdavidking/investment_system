import pandas as pd
import numpy as np
from database.db_manager import DBManager



class FinancialRatioEngine:
    def __init__(self, db: DBManager):
        self.db = db

    # -----------------------------------
    # HELPERS
    # -----------------------------------
    def _latest_fundamentals(self, stock_id):
        q = f"""
        SELECT *
        FROM fundamentals
        WHERE stock_id = {stock_id}
        ORDER BY date DESC
        LIMIT 1
        """
        df = self.db.read_df(q)
        return None if df.empty else df.iloc[0]

    def _latest_price(self, stock_id):
        q = f"""
        SELECT close
        FROM prices
        WHERE stock_id = {stock_id}
        ORDER BY date DESC
        LIMIT 1
        """
        df = self.db.read_df(q)
        return None if df.empty else float(df.iloc[0]["close"])

    # -----------------------------------
    # METRIC COMPUTATION
    # -----------------------------------
    def compute_metrics(self, stock_id):
        f = self._latest_fundamentals(stock_id)
        price = self._latest_price(stock_id)

        if f is None or price is None:
            return None

        # -------------------------------
        # SAFE EXTRACTION
        # -------------------------------
        net_income = f.net_income
        equity = f.equity
        debt = f.debt
        assets = f.total_assets
        liabilities = f.total_liabilities
        fcf = f.free_cash_flow

        # -------------------------------
        # RATIOS (SAFE)
        # -------------------------------
        roe = net_income / equity if equity and equity > 0 else None
        roce = net_income / (assets - liabilities) if assets and liabilities else None
        debt_to_equity = debt / equity if equity and debt else None

        pe = price / (net_income / 1e7) if net_income else None  # crude EPS proxy
        pb = price / (equity / 1e7) if equity else None
        fcf_yield = fcf / (price * 1e7) if fcf else None

        return {
            "roe": roe,
            "roce": roce,
            "debt_to_equity": debt_to_equity,
            "pe_ratio": pe,
            "pb_ratio": pb,
            "fcf_yield": fcf_yield
        }

    # -----------------------------------
    # UPDATE INDICATORS TABLE
    # -----------------------------------
    def update_indicators(self):
        stocks = self.db.read_df("SELECT stock_id FROM stocks")

        rows = []

        for _, row in stocks.iterrows():
            metrics = self.compute_metrics(row.stock_id)
            if metrics is None:
                continue

            rows.append({
                "stock_id": row.stock_id,
                "date": pd.Timestamp.today().date(),
                **metrics
            })

        if rows:
            df = pd.DataFrame(rows)
            self.db.write_df(df, "indicators")
