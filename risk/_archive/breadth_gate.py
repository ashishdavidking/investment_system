import pandas as pd
from database.db_manager import DBManager
from config.settings import DB_PATH


LOOKBACK_DAYS = 20        # performance window
MIN_OUTPERFORMERS = 2     # non-NIFTY indices
MIN_SECTOR_NET = 1        # winners > losers


INDEX_GROUPS = {
    "benchmark": ["NIFTY"],
    "market_cap": ["CNXMIDCAP", "CNXSMALLCAP"],
    "sectors": [
        "BANKNIFTY", "CNXIT", "CNXPHARMA", "CNXFMCG", "CNXAUTO",
        "CNXMETAL", "CNXREALTY", "CNXENERGY", "CNXINFRA",
        "CNXPSUBANK", "CNXFINANCE", "CNXMEDIA", "CNXCOMMODITIES",
        "CNXCONSUMPTION", "CNXPSE", "CNXSERVICE",
        "NIFTY_PVT_BANK", "NIFTY_OIL_AND_GAS", "NIFTY_HEALTHCARE",
        "NIFTY_IND_DEFENCE"
    ]
}


def compute_breadth_gate():
    db = DBManager(DB_PATH)

    prices = db.read_df("""
        SELECT date, symbol, close
        FROM index_prices
        ORDER BY date
    """)

    prices["date"] = pd.to_datetime(prices["date"])

    # ------------------------------------------------------------
    # Compute rolling returns
    # ------------------------------------------------------------
    prices["ret"] = prices.groupby("symbol")["close"].pct_change(LOOKBACK_DAYS)

    # Pivot for easier comparison
    pivot = prices.pivot(index="date", columns="symbol", values="ret").dropna()

    results = []

    for date, row in pivot.iterrows():
        nifty_ret = row.get("NIFTY")
        if pd.isna(nifty_ret):
            continue

        # --- 1. Non-NIFTY outperformers ---
        outperformers = (row > nifty_ret).sum() - 1  # exclude NIFTY itself

        cond_outperform = outperformers >= MIN_OUTPERFORMERS

        # --- 2. Midcap / Smallcap participation ---
        mc_ok = any(
            row.get(sym, -1) > nifty_ret
            for sym in INDEX_GROUPS["market_cap"]
        )

        # --- 3. Sector breadth ---
        sector_rets = [
            row.get(sym)
            for sym in INDEX_GROUPS["sectors"]
            if sym in row
        ]

        sector_rets = [r for r in sector_rets if not pd.isna(r)]

        sector_net = sum(r > nifty_ret for r in sector_rets) - \
                     sum(r <= nifty_ret for r in sector_rets)

        cond_sector = sector_net >= MIN_SECTOR_NET

        breadth_pass = cond_outperform and mc_ok and cond_sector

        results.append({
            "date": date.date().isoformat(),
            "breadth_pass": int(breadth_pass)
        })

    # ------------------------------------------------------------
    # Persist into alpha_gates_daily
    # ------------------------------------------------------------
    rows = []
    for r in results:
        rows.append({
            "date": r["date"],
            "breadth_pass": r["breadth_pass"],
            "expansion_pass": 0,   # placeholder
            "coherence_pass": 0,   # placeholder
            "fail_override": 0
        })

    db.insert_or_replace("alpha_gates_daily", rows)
    db.close()
