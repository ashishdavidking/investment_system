from investment_system.database.db_manager import DBManager
from investment_system.config.settings import DB_PATH
from investment_system.sector_cycle import SectorCycleEngine
from investment_system.historical_signal_engine import HistoricalSignalEngine
import pandas as pd

def run_all():
    db = DBManager(DB_PATH)

    # ---- Sector cycles ----
    sector_engine = SectorCycleEngine(db)

    dates = db.read_df("SELECT DISTINCT date FROM prices ORDER BY date")
    dates["date"] = pd.to_datetime(dates["date"])
    dates = dates[
        (dates["date"].dt.month.isin([1,4,7,10])) &
        (dates["date"].dt.day <= 5)
    ]

    sectors = db.read_df("SELECT DISTINCT sector FROM stocks")["sector"]

    for d in dates["date"]:
        for sector in sectors:
            sector_engine.update_sector_state(sector, d.strftime("%Y-%m-%d"))

    # ---- Historical signals ----
    HistoricalSignalEngine(db).run(start_date="2016-01-01")

    print("✅ Sector cycles & historical signals completed")

if __name__ == "__main__":
    run_all()
