from nsetools import Nse
from database.db_manager import DBManager
from config.settings import DB_PATH
from datetime import date

nse = Nse()

INDEX_MAP = {
    "NIFTY": "NIFTY 50",
    "BANKNIFTY": "NIFTY BANK",
    "FIN": "NIFTY FIN SERVICE",
    "PSUBANK": "NIFTY PSU BANK",
    "PVTBANK": "NIFTY PVT BANK",
    "MIDCAP": "NIFTY MIDCAP 50",
    "SMALLCAP": "NIFTY SMLCAP 250",
    "IT": "NIFTY IT",
    "FMCG": "NIFTY FMCG",
    "PHARMA": "NIFTY PHARMA",
    "AUTO": "NIFTY AUTO",
    "METAL": "NIFTY METAL",
    "REALTY": "NIFTY REALTY",
    "ENERGY": "NIFTY ENERGY",
    "INFRA": "NIFTY INFRA",
    "CONSUMPTION": "NIFTY CONSUMPTION",
}

def ingest_indices(as_of_date: str | None = None):
    db = DBManager(DB_PATH)
    rows = []

    ingest_date = as_of_date if as_of_date else date.today().isoformat()

    for sym, idx_name in INDEX_MAP.items():
        try:
            q = nse.get_index_quote(idx_name)
        except Exception as e:
            print(f"❌ Skipping {idx_name}: {e}")
            continue

        rows.append({
            "symbol": sym,
            "date": ingest_date,
            "close": float(q["last"])
        })

    db.insert_or_replace("index_prices", rows)
    db.close()

    print(f"[NSE Ingest] Stored {len(rows)} indices for {ingest_date}")


if __name__ == "__main__":
    ingest_indices()
