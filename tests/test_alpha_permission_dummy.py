"""
Dummy test for Alpha Permission Engine

Purpose:
- Validate 7-day persistence rule
- Validate 7-day cooldown rule
- No market data, no indicators, no returns

This file MUST NEVER be imported by production code.
"""

from datetime import date, timedelta
from database.db_manager import DBManager
from config.settings import DB_PATH
from risk.alpha_permission import compute_alpha_permission
import pandas as pd


def generate_dummy_gates():
    """
    Creates a deterministic sequence:
    Day 1–6   : raw pass TRUE (should NOT permit alpha)
    Day 7     : raw pass TRUE (alpha ON)
    Day 8     : raw pass FALSE (alpha OFF, cooldown starts)
    Day 9–14  : raw pass TRUE (still cooldown, alpha OFF)
    Day 15    : raw pass TRUE (alpha ON again)
    """

    start = date(2026, 1, 1)
    rows = []

    for i in range(15):
        d = start + timedelta(days=i)

        if i <= 6:
            # Days 1–7: clean pass
            breadth = expansion = coherence = True
            fail_override = False

        elif i == 7:
            # Day 8: hard failure
            breadth = expansion = coherence = False
            fail_override = True

        else:
            # Days 9–15: clean pass again
            breadth = expansion = coherence = True
            fail_override = False

        rows.append({
            "date": d.isoformat(),
            "breadth_pass": breadth,
            "expansion_pass": expansion,
            "coherence_pass": coherence,
            "fail_override": fail_override
        })

    return rows


def insert_dummy_data(db):
    db.conn.execute("DELETE FROM alpha_gates_daily")
    db.conn.commit()

    rows = generate_dummy_gates()
    db.insert_or_replace("alpha_gates_daily", rows)


def run_test():
    db = DBManager(DB_PATH)

    print("▶ Inserting dummy alpha gate data...")
    insert_dummy_data(db)

    print("▶ Computing alpha permission...")
    compute_alpha_permission()

    print("\n▶ Resulting alpha_permission table:\n")
    df = pd.read_sql(
        """
        SELECT
            date,
            raw_alpha_pass,
            persistence_count,
            cooldown_remaining,
            alpha_permitted
        FROM alpha_permission
        ORDER BY date
        """,
        db.conn
    )

    print(df.to_string(index=False))
    db.close()


if __name__ == "__main__":
    run_test()
