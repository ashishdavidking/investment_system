# from config.settings import TOP_N, REBALANCE_FREQUENCY
# print("TOP_N =", TOP_N)
# print("REBALANCE_FREQUENCY =", REBALANCE_FREQUENCY)





# =====================================================
# CORE SYSTEM SETTINGS
# =====================================================

DB_PATH = "investment.db"

# =====================================================
# PORTFOLIO CONSTRUCTION
# =====================================================

TOP_N = 10

MAX_POSITION_WEIGHT = 0.25
MAX_SECTOR_WEIGHT = 0.70

# Cash is allowed by design

# =====================================================
# REBALANCING
# =====================================================

# REBALANCE_FREQUENCY = "quarterly"   # "monthly" or "quarterly"

REBALANCE_FREQUENCY = "monthly"   # "monthly" or "quarterly"


# =====================================================
# RISK / FUTURE GUARDS
# =====================================================

MIN_MARGIN_OF_SAFETY = 0.25
