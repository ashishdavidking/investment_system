import pandas as pd
from database.db_manager import DBManager

from config.settings import DB_PATH

db = DBManager(DB_PATH)

# ---------------------------------------
# Load data
# ---------------------------------------
prices = db.read_df("""
    SELECT date, close
    FROM index_prices
    WHERE symbol = 'NIFTY'
    ORDER BY date
""")

gate = db.read_df("""
    SELECT date, alpha_permitted
    FROM alpha_permission
""")

db.close()

prices["date"] = pd.to_datetime(prices["date"], format="mixed")
gate["date"] = pd.to_datetime(gate["date"], format="mixed")


df = prices.merge(gate, on="date", how="left")
df["alpha_permitted"] = df["alpha_permitted"].fillna(0)

# ---------------------------------------
# Strategy logic
# ---------------------------------------
df["ret"] = df["close"].pct_change()

# Naive trend-following signal
df["signal"] = (df["ret"] > 0).astype(int)

# Strategy WITHOUT gate
df["strategy_ret_no_gate"] = df["signal"].shift(1) * df["ret"]

# Strategy WITH gate
df["strategy_ret_with_gate"] = (
    df["signal"].shift(1) *
    df["ret"] *
    df["alpha_permitted"]
)

df = df.dropna()

# ---------------------------------------
# Performance
# ---------------------------------------
df["equity_no_gate"] = (1 + df["strategy_ret_no_gate"]).cumprod()
df["equity_with_gate"] = (1 + df["strategy_ret_with_gate"]).cumprod()

# Summary
summary = {
    "Total Return (No Gate)": df["equity_no_gate"].iloc[-1] - 1,
    "Total Return (With Gate)": df["equity_with_gate"].iloc[-1] - 1,
    "Days Traded (No Gate)": df["signal"].sum(),
    "Days Traded (With Gate)": (df["signal"] * df["alpha_permitted"]).sum(),
}

print("\n=== BACKTEST SUMMARY ===")
for k, v in summary.items():
    print(f"{k}: {v:.2%}" if "Return" in k else f"{k}: {int(v)}")
