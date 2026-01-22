from costs.base import TransactionCostModel


class EquityDeliveryCost(TransactionCostModel):
    """
    Zerodha-style Equity Delivery charges (NSE)
    """

    # --- Rates ---
    BROKERAGE = 0.0

    STT_RATE = 0.001            # 0.1% buy & sell
    EXCHANGE_TXN = 0.0000297    # NSE
    SEBI_CHARGE = 10 / 1e7      # ₹10 per crore
    STAMP_DUTY = 0.00015        # Buy side only

    GST_RATE = 0.18
    STT_RATE = 0.00025  # sell only
    DP_CHARGE = 15.34           # Sell side only, per scrip

    def calculate(self, turnover_value: float, side: str, n_scrips: int = 1) -> float:
        brokerage = self.BROKERAGE * turnover_value

        stt = self.STT_RATE * turnover_value if side == "sell" else 0.0
        exchange_txn = self.EXCHANGE_TXN * turnover_value
        sebi = self.SEBI_CHARGE * turnover_value

        stamp = self.STAMP_DUTY * turnover_value if side == "buy" else 0.0
        dp = self.DP_CHARGE * n_scrips if side == "sell" else 0.0

        gst = self.GST_RATE * (brokerage + exchange_txn + sebi)

        return (
            brokerage +
            stt +
            exchange_txn +
            sebi +
            stamp +
            dp +
            gst
        )


        return total_cost
