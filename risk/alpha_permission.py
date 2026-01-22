# What persistence means in your system

# Alpha is not allowed immediately when gates turn green.

# Instead:

# Day 1 → gate passes ❌ (wait)

# Day 2 → gate passes ❌ (wait)

# Day 3 → gate passes ✅ ALPHA ON

# So alpha is only permitted after 3 consecutive confirmations.
# What cooldown does (mechanically)

# Once alpha turns OFF after being ON:

# System forces alpha = OFF

# For 7 full trading days

# Even if all gates turn green again

# That is intentional suppression of re-entry.

import pandas as pd
from database.db_manager import DBManager
from config.settings import DB_PATH

PERSIST_DAYS = 3
COOLDOWN_DAYS = 1

def compute_alpha_permission():
    db = DBManager(DB_PATH)

    df = db.read_df("""
    SELECT
        date,
        COALESCE(breadth_pass,0)   AS breadth_pass,
        COALESCE(expansion_pass,0) AS expansion_pass,
        COALESCE(coherence_pass,0) AS coherence_pass
    FROM alpha_gates_daily
    ORDER BY date
    """)

    df["date"] = pd.to_datetime(df["date"], format="mixed")

    df["raw_alpha_pass"] = (
        (df["breadth_pass"] == 1) &
        (df["expansion_pass"] == 1) &
        (df["coherence_pass"] == 1)
    ).astype(int)

    persistence = 0
    cooldown = 0
    alpha = []

    for raw in df["raw_alpha_pass"]:
        if cooldown > 0:
            cooldown -= 1
            persistence = 0
            alpha.append(0)
        else:
            if raw:
                persistence += 1
                alpha.append(1 if persistence >= PERSIST_DAYS else 0)
            else:
                if persistence > 0:
                    cooldown = COOLDOWN_DAYS
                persistence = 0
                alpha.append(0)

    df["alpha_permitted"] = alpha

    db.conn.execute("DELETE FROM alpha_permission;")

    rows = [
        {
            "date": d.date().isoformat(),
            "breadth_pass": int(b),
            "expansion_pass": int(e),
            "coherence_pass": int(c),
            "raw_alpha_pass": int(r),
            "alpha_permitted": int(a)
        }
        for d,b,e,c,r,a in zip(
            df["date"],
            df["breadth_pass"],
            df["expansion_pass"],
            df["coherence_pass"],
            df["raw_alpha_pass"],
            df["alpha_permitted"]
        )
    ]

    db.insert_or_replace("alpha_permission", rows)
    db.close()

    print("[Alpha Permission] Daily regime built successfully")

if __name__ == "__main__":
    compute_alpha_permission()
