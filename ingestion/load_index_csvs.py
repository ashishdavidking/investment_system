import pandas as pd
from pathlib import Path
from database.db_manager import DBManager
from config.settings import DB_PATH

# -------------------------------------------------
# CONFIG
# -------------------------------------------------

DATA_DIR = Path(__file__).resolve().parents[1] / "data"

SYMBOL_MAP = {
    "NIFTY 50": "NIFTY",
    "NIFTY BANK": "BANKNIFTY",
    "NIFTY IT": "IT",
    "NIFTY FMCG": "FMCG",
    "NIFTY AUTO": "AUTO",
    "NIFTY PSU BANK": "PSUBANK",
    "NIFTY 500": "NIFTY500",
}

CLOSE_COL_CANDIDATES = [
    "CLOSE",
    "CLOSE PRICE",
    "PR CLOSE",
    "LAST",
    "LAST PRICE",
]


# -------------------------------------------------
# HELPERS
# -------------------------------------------------
def normalize_symbol(filename: str) -> str:
    fname = filename.upper()
    for key, val in SYMBOL_MAP.items():
        if key in fname:
            return val
    raise ValueError(f"[FILENAME ERROR] Cannot map symbol from file: {filename}")


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    df.columns = (
        df.columns
        .astype(str)
        .str.strip()
        .str.upper()
        .str.replace(r"\s+", " ", regex=True)
    )
    return df


def find_close_column(columns):
    for c in CLOSE_COL_CANDIDATES:
        if c in columns:
            return c
    raise ValueError(f"[COLUMN ERROR] No close column found. Columns = {list(columns)}")


# -------------------------------------------------
# MAIN LOADER
# -------------------------------------------------
def load_index_csvs():
    print("\n[INDEX CSV LOADER START]")
    print("Reading from:", DATA_DIR)

    if not DATA_DIR.exists():
        raise RuntimeError(f"[PATH ERROR] Folder does not exist: {DATA_DIR}")

    csv_files = list(DATA_DIR.glob("*.csv"))
    if not csv_files:
        raise RuntimeError(f"[NO FILES] No CSV files found in {DATA_DIR}")

    db = DBManager(DB_PATH)
    rows = []

    for csv_file in csv_files:
        print(f"\nProcessing: {csv_file.name}")

        symbol = normalize_symbol(csv_file.name)
        df = pd.read_csv(csv_file)
        df = normalize_columns(df)

        if "DATE" not in df.columns:
            raise ValueError(f"[COLUMN ERROR] DATE column missing in {csv_file.name}")

        close_col = find_close_column(df.columns)

        df["DATE"] = pd.to_datetime(df["DATE"], format="mixed")
        df[close_col] = (
            df[close_col]
            .astype(str)
            .str.replace(",", "", regex=False)
            .astype(float)
        )

        count = 0
        for _, r in df.iterrows():
            rows.append({
                "symbol": symbol,
                "date": r["DATE"].date().isoformat(),
                "close": float(r[close_col]),
            })
            count += 1

        print(f"  ✔ Loaded {count} rows for {symbol}")

    if not rows:
        raise RuntimeError("[FATAL] Rows list is empty after processing all files")

    db.insert_or_replace("index_prices", rows)
    db.close()

    print(f"\n[Index CSV Load COMPLETE] Inserted {len(rows)} rows")


# -------------------------------------------------
# ENTRY POINT
# -------------------------------------------------
if __name__ == "__main__":
    load_index_csvs()
