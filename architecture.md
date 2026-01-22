# Investment System Architecture (v1.2)

## Purpose
This repository implements a **professional-grade Indian equity investment system** designed with a clear separation between **alpha generation** and **beta exposure**. The core architectural principle is that **alpha and beta are different behaviors**, not competing strategies, and must be deployed under different market regimes.

This document captures the system architecture as of the **v1.2 save point**, where all plumbing, backtesting integrity, and portfolio construction logic are considered **locked and validated**.

---

## High-Level Design

The system is composed of four independent but coordinated layers:

1. **Data Layer** – point-in-time accurate market data
2. **Signal Layer (Alpha Engine)** – stock- and sector-level conviction signals
3. **Portfolio Layer** – constraint-aware capital allocation
4. **Regime Layer (Alpha–Beta Switch)** – determines system behavior

Each layer has a single responsibility and is intentionally decoupled from the others.

---

## 1. Data Layer

**Responsibility:** Provide clean, point-in-time correct inputs.

- Universe: NIFTY 500 (Yahoo Finance symbols)
- Tables:
  - `stocks` – symbol, sector, metadata
  - `prices` – daily OHLCV data
  - `signals` – dated BUY / HOLD / REDUCE / AVOID signals with conviction
  - `sectors` – sector cycle state (experimental)

**Key Principle:**
> All downstream components must only access data available **as of the evaluation date**.

Lookahead bias has been explicitly eliminated.

---

## 2. Signal Layer (Alpha Engine)

**Responsibility:** Decide *what is worth owning*.

- Generates discrete signals: `BUY`, `HOLD`, `REDUCE`, `AVOID`
- Each signal is accompanied by a **conviction score**
- Signals are intentionally **scarce** and conservative

**Design Philosophy:**
- False positives are more dangerous than missed opportunities
- Alpha is only pursued when conviction is high

This layer does **not** concern itself with:
- Portfolio size
- Exposure targets
- Market beta

---

## 3. Portfolio Layer

**Responsibility:** Decide *how capital is allocated*, given signals.

### Key Characteristics
- Point-in-time portfolio construction (`as_of_date` enforced)
- Top-N selection with **signal-aware buckets**
  - Core: `BUY`, `HOLD`
  - Fillers: `REDUCE`
- Sleeve-based exposure model:
  - Core sleeve (default ~70%)
  - Filler sleeve (default ~30%)

### Constraints
- Position caps and sector caps are defined **relative to sleeves**, not total capital
- Cash is an explicit and allowed outcome
- No forced full investment in production mode

**Key Principle:**
> Portfolio construction must never manufacture exposure that signals did not earn.

---

## 4. Regime Layer (Alpha–Beta Switch)

**Responsibility:** Decide *how the system behaves*.

The system operates in two mutually exclusive modes:

### 🌱 Alpha Mode ("Green Grass")
- Environment: constructive trends, persistent leadership
- Behavior:
  - Stock selection enabled
  - Conviction-weighted allocation
  - Concentrated, active portfolio
- Objective: **Generate alpha over NIFTY**

### 🌾 Beta Mode ("Dry Season")
- Environment: unstable trends, leadership churn
- Behavior:
  - Alpha engine disabled or de-emphasized
  - Capital allocated to beta proxy (e.g., NIFTY exposure or cash)
- Objective: **Avoid underperformance and preserve capital**

**Key Insight:**
> The system does not attempt to generate alpha at all times.

---

## Backtesting Philosophy

- Backtests are **diagnostic tools**, not performance marketing
- Forced full-investment runs are used only to test **ranking power**
- Production metrics are evaluated under realistic exposure constraints

**Accepted Trade-off:**
- Lower CAGR is acceptable if achieved with:
  - Low drawdown
  - Low beta
  - Low correlation

---

## What Is Locked at v1.2

- Data integrity and point-in-time correctness
- Signal semantics and scarcity
- Portfolio construction logic
- Exposure and cap interpretation
- Clear separation of alpha vs beta responsibilities

From this point onward:
- **No further plumbing changes are expected**
- All future work focuses on:
  - Regime definition
  - Signal expansion
  - Alpha activation timing

---

## Final Architectural Principle

> **Alpha is conditional. Beta is continuous.**

This system is designed to respect that distinction.

