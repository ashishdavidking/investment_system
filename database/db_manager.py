import sqlite3
import pandas as pd
from pathlib import Path

class DBManager:
    def __init__(self, db_path="investment.db"):
        self.db_path = db_path
        self.conn = sqlite3.connect(self.db_path)
        self.conn.execute("PRAGMA foreign_keys = ON")

    def execute_script(self, script_path):
        with open(script_path, "r") as f:
            self.conn.executescript(f.read())
        self.conn.commit()

    def write_df(self, df, table):
        cols = ",".join(df.columns)
        placeholders = ",".join(["?"] * len(df.columns))

        sql = f"""
        INSERT OR IGNORE INTO {table} ({cols})
        VALUES ({placeholders})
        """

        self.conn.executemany(sql, df.values.tolist())
        self.conn.commit()

    def read_df(self, query: str) -> pd.DataFrame:
        return pd.read_sql(query, self.conn)

    def close(self):
        self.conn.close()
   
    def insert_or_replace(self, table, rows):
        """
        rows: list of dicts
        """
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
