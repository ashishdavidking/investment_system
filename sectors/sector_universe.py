import pandas as pd
from database.db_manager import DBManager


class SectorUniverse:
    def __init__(self, db: DBManager):
        self.db = db

    def assign_sector(self, symbol, sector_name):
        q = f"""
        UPDATE stocks
        SET sector = '{sector_name}'
        WHERE symbol = '{symbol}'
        """
        self.db.conn.execute(q)
        self.db.conn.commit()

    def bulk_assign(self, mapping: dict):
        """
        mapping = {
            "RELIANCE.NS": "Energy",
            "TCS.NS": "IT",
            ...
        }
        """
        for sym, sec in mapping.items():
            self.assign_sector(sym, sec)

    def get_sector_stocks(self, sector):
        q = f"""
        SELECT stock_id FROM stocks
        WHERE sector = '{sector}'
        """
        return self.db.read_df(q)
