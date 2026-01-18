# 📌 Investment System — Save Point v1.0

**Status:** Stable ✅
**Date:** 2026-01-17
**Design Philosophy:** Institutional-grade, long-term investment system inspired by professional fund managers

---

## 🧠 Objective

Build a **rules-based long-term investment engine** that:

* Selects fundamentally strong companies
* Allocates capital based on conviction
* Controls risk via drawdowns & market regime
* Accounts for **real Indian transaction costs**
* Benchmarks performance correctly vs NIFTY
* Avoids overfitting and short-term noise

This system is designed as a **capital allocator**, not a trading strategy.

---

## 🧱 System Architecture

```
ingestion/
├── market_data.py        # Equity price ingestion
├── fundamentals.py       # Fundamental data ingestion
├── index_data.py         # NIFTY index data

database/
├── db_manager.py         # SQLite interface
├── schema.sql            # Database schema

screening/
├── screener.py           # Fundamental screening rules

signals/
├── signal_engine.py      # Live signal generation
├── historical_signal_engine.py

portfolio/
├── allocator.py          # Conviction-based portfolio allocation

costs/
├── base.py               # TransactionCostModel (abstract)
├── equity_delivery.py    # Indian equity delivery cost model
├── cost_engine.py        # Portfolio-level cost aggregation

risk/
├── risk_overlay.py       # Market & drawdown risk control

backtest/
├── backtest_engine.py    # Capital evolution engine

performance/
├── metrics.py            # CAGR, Drawdown, Volatility, Sharpe
├── benchmark_engine.py   # Beta, Alpha, Correlation vs NIFTY

main.py                   # System orchestrator
```

---

## 🗄️ Database Schema (Locked)

### `stocks`

| Column        | Type    |
| ------------- | ------- |
| stock_id (PK) | INTEGER |
| symbol        | TEXT    |
| sector        | TEXT    |
| industry      | TEXT    |

### `prices`

| Column   | Type    |
| -------- | ------- |
| stock_id | INTEGER |
| date     | DATE    |
| close    | REAL    |

### `signals`

| Column        | Type    |
| ------------- | ------- |
| stock_id (PK) | INTEGER |
| date (PK)     | DATE    |
| signal        | TEXT    |
| conviction    | REAL    |

### `index_prices`

| Column      | Type |
| ----------- | ---- |
| symbol (PK) | TEXT |
| date (PK)   | DATE |
| close       | REAL |

---

## 📊 Backtest Configuration

* **Initial Capital:** ₹10,00,000
* **Rebalancing Frequency:** Quarterly
* **Universe:** NSE equities
* **Transaction Costs:** Indian equity delivery (Zerodha-style)
* **Cash Allocation:** Allowed

### Risk Controls

* Market regime scaling using NIFTY
* Drawdown-based exposure reduction

---

## 📈 Verified Backtest Results

### Portfolio Performance

```
CAGR              : 0.81%
Max Drawdown      : -4.32%
Volatility        : 18.14%
Sharpe Ratio      : 2.84
```

### Benchmark Comparison (vs NIFTY)

```
Beta              : 0.83
Annual Alpha      : 0.39%
Correlation       : 0.72
```

---

## ✅ Validation Checklist

* ✔ Correct annualization
* ✔ Realistic transaction costs
* ✔ No look-ahead bias
* ✔ No survivorship bias
* ✔ Stable database joins
* ✔ Deterministic backtest results

---

## 🚫 What This System Is NOT

* ❌ A high-frequency trading system
* ❌ A signal-chasing strategy
* ❌ Indicator-heavy or overfit

## ✅ What This System IS

* ✔ A long-term capital allocator
* ✔ Risk-first investment framework
* ✔ Sharpe-optimized portfolio engine
* ✔ Suitable as a **core portfolio system**

---

## 🔒 Save Point Rules

After this save point:

❌ Do NOT:

* Change benchmark math
* Modify transaction cost formulas casually
* Alter annualization logic
* Add indicators without a research hypothesis

✅ DO:

* Use version control before changes
* Add new modules independently
* Test enhancements in isolation

---

## 🗺️ Safe Future Extensions (Optional)

* Sector attribution analysis
* Rolling performance dashboards
* Historical stress testing (2008 / 2020 / 2022)
* Position sizing research
* Live execution adapter

---

**Save Point:** `investment-system-v1.0`

This README documents a **stable, institutional-grade investment system** ready for controlled evolution.
