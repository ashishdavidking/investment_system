CREATE TABLE IF NOT EXISTS alpha_gates_daily (
    date DATE PRIMARY KEY,
    breadth_pass BOOLEAN NOT NULL,
    expansion_pass BOOLEAN NOT NULL,
    coherence_pass BOOLEAN NOT NULL,
    fail_override BOOLEAN NOT NULL
);
