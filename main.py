from database.db_manager import DBManager
from config.settings import DB_PATH

from backtest.backtest_engine import BacktestEngine
from performance.metrics import PerformanceMetrics
from benchmark.benchmark_engine import BenchmarkEngine


# -------------------------------------------------
# Backtest Orchestrator (Default Entry Point)
# -------------------------------------------------
def run_backtest():
    db = DBManager(DB_PATH)

    # -----------------------------
    # Run Backtest
    # -----------------------------
    bt = BacktestEngine(db)
    equity_curve = bt.run()

    print("📈 BACKTEST RESULT (Last 5 rows)")
    print(equity_curve.tail())

    # -----------------------------
    # Performance Metrics
    # -----------------------------
    metrics = PerformanceMetrics(equity_curve)

    print("\n📊 PERFORMANCE SUMMARY")
    print(metrics.summary())

    # -----------------------------
    # Benchmark Comparison
    # -----------------------------
    bench = BenchmarkEngine(db)
    bench_stats = bench.compare(equity_curve)

    print("\n📊 BENCHMARK COMPARISON (vs NIFTY)")
    print(bench_stats)

    db.close()


# -------------------------------------------------
# Main
# -------------------------------------------------
if __name__ == "__main__":
    run_backtest()
