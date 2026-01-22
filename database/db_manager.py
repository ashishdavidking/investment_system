import sqlite3
import pandas as pd
from pathlib import Path


class DBManager:
    def __init__(self, db_path="investment.db"):
        self.db_path = db_path
        self.conn = sqlite3.connect(self.db_path)
        self.conn.execute("PRAGMA foreign_keys = ON")

    # --------------------------------------------------
    # Execute SQL script
    # --------------------------------------------------
    def execute_script(self, script_path):
        with open(script_path, "r") as f:
            self.conn.executescript(f.read())
        self.conn.commit()

    # --------------------------------------------------
    # Write DataFrame (INSERT OR IGNORE)
    # --------------------------------------------------
    def write_df(self, df: pd.DataFrame, table: str):
        if df is None or df.empty:
            return

        cols = ",".join(df.columns)
        placeholders = ",".join(["?"] * len(df.columns))

        sql = f"""
        INSERT OR IGNORE INTO {table} ({cols})
        VALUES ({placeholders})
        """

        self.conn.executemany(sql, df.values.tolist())
        self.conn.commit()

    # --------------------------------------------------
    # Read query → DataFrame
    # --------------------------------------------------
    def read_df(self, query: str) -> pd.DataFrame:
        return pd.read_sql(query, self.conn)

    # --------------------------------------------------
    # Insert or Replace (LIST[DICT] or DataFrame)
    # --------------------------------------------------
    def insert_or_replace(self, table: str, rows):
        """
        rows: list[dict] OR pandas.DataFrame
        """

        if rows is None:
            return

        # ---- DataFrame support (FIX) ----
        if isinstance(rows, pd.DataFrame):
            if rows.empty:
                return
            rows = rows.to_dict(orient="records")

        # ---- Now guaranteed list[dict] ----
        if not rows:
            return

        keys = rows[0].keys()
        columns = ", ".join(keys)
        placeholders = ", ".join(["?"] * len(keys))

        sql = f"""
        INSERT OR REPLACE INTO {table}
        ({columns})
        VALUES ({placeholders})
        """

        values = [tuple(row[k] for k in keys) for row in rows]

        self.conn.executemany(sql, values)
        self.conn.commit()

    # --------------------------------------------------
    # Close connection
    # --------------------------------------------------
    def close(self):
        self.conn.close()
