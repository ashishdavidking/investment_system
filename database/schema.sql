-- ===============================
-- CORE MASTER TABLES
-- ===============================

CREATE TABLE IF NOT EXISTS stocks (
    stock_id INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol TEXT UNIQUE,
    name TEXT,
    sector TEXT,
    industry TEXT
);

CREATE TABLE IF NOT EXISTS sectors (
    sector_id INTEGER PRIMARY KEY AUTOINCREMENT,
    sector_name TEXT UNIQUE,
    cycle_stage TEXT,              -- early, mid, late, down
    sentiment_score REAL,
    last_updated DATE
);

CREATE TABLE IF NOT EXISTS index_prices (
    symbol TEXT,
    date   DATE,
    close  REAL,
    PRIMARY KEY (symbol, date)
);




-- ===============================
-- MARKET DATA
-- ===============================

CREATE TABLE IF NOT EXISTS prices (
    stock_id INTEGER,
    date DATE,
    open REAL,
    high REAL,
    low REAL,
    close REAL,
    volume REAL,
    PRIMARY KEY (stock_id, date),
    FOREIGN KEY (stock_id) REFERENCES stocks(stock_id)
);

-- ===============================
-- FUNDAMENTAL DATA
-- ===============================

CREATE TABLE IF NOT EXISTS fundamentals (
    stock_id INTEGER,
    date DATE,
    revenue REAL,
    net_income REAL,
    operating_cash_flow REAL,
    free_cash_flow REAL,
    total_assets REAL,
    total_liabilities REAL,
    debt REAL,
    equity REAL,
    PRIMARY KEY (stock_id, date),
    FOREIGN KEY (stock_id) REFERENCES stocks(stock_id)
);

-- ===============================
-- INDICATORS & METRICS
-- ===============================

CREATE TABLE IF NOT EXISTS indicators (
    stock_id INTEGER,
    date DATE,
    roe REAL,
    roce REAL,
    debt_to_equity REAL,
    pe_ratio REAL,
    pb_ratio REAL,
    fcf_yield REAL,
    intrinsic_low REAL,
    intrinsic_base REAL,
    intrinsic_high REAL,
    PRIMARY KEY (stock_id, date),
    FOREIGN KEY (stock_id) REFERENCES stocks(stock_id)
);

-- ===============================
-- SIGNALS & DECISIONS
-- ===============================

CREATE TABLE IF NOT EXISTS signals (
    stock_id INTEGER,
    date DATE,
    signal TEXT,               -- BUY / HOLD / REDUCE / AVOID
    conviction REAL,           -- 0–1 scale
    rationale TEXT,
    PRIMARY KEY (stock_id, date),
    FOREIGN KEY (stock_id) REFERENCES stocks(stock_id)
);

-- ===============================
-- PORTFOLIO & PERFORMANCE
-- ===============================

CREATE TABLE IF NOT EXISTS portfolio (
    stock_id INTEGER,
    entry_date DATE,
    weight REAL,
    entry_price REAL,
    PRIMARY KEY (stock_id, entry_date)
);

CREATE TABLE IF NOT EXISTS performance (
    date DATE PRIMARY KEY,
    portfolio_value REAL,
    drawdown REAL,
    cash_weight REAL
);
-- ===============================
-- alpha_permission
-- ===============================
CREATE TABLE IF NOT EXISTS alpha_permission (
    date DATE PRIMARY KEY,

    -- Gate outputs
    breadth_pass BOOLEAN NOT NULL,
    expansion_pass BOOLEAN NOT NULL,
    coherence_pass BOOLEAN NOT NULL,

    -- Kill switch
    fail_override BOOLEAN NOT NULL,

    -- Derived state
    raw_alpha_pass BOOLEAN NOT NULL,
    persistence_count INTEGER NOT NULL,
    cooldown_remaining INTEGER NOT NULL,

    -- Final verdict (ONLY field system should read)
    alpha_permitted BOOLEAN NOT NULL,

    notes TEXT
);