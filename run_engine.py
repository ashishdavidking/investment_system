from investment_system.database.db_manager import DBManager
from investment_system.signals.historical_signal_engine import HistoricalSignalEngine

def main():
    # 1. Initialize DB
    db = DBManager() 
    engine = HistoricalSignalEngine(db)
    
    # 2. Run with a small date range for testing
    print("Starting Engine...")
    engine.run(start_date="2023-01-01") 
    print("Done!")

if __name__ == "__main__":
    main()