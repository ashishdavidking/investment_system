from costs.equity_delivery import EquityDeliveryCost


class CostEngine:
    def __init__(self, model=None):
        # Allow model injection (delivery, intraday, futures, etc.)
        self.model = model or EquityDeliveryCost()

    def calculate_portfolio_cost(self, prev_weights, new_weights, equity):
        """
        prev_weights : dict {symbol: weight}
        new_weights  : dict {symbol: weight}
        equity       : total portfolio equity (INR)

        returns      : total transaction cost (INR)
        """

        buy_turnover = 0.0
        sell_turnover = 0.0
        sell_scrips = 0

        symbols = set(prev_weights.keys()) | set(new_weights.keys())

        for sym in symbols:
            prev_w = prev_weights.get(sym, 0.0)
            new_w = new_weights.get(sym, 0.0)

            diff = new_w - prev_w

            # Buy
            if diff > 0:
                buy_turnover += diff

            # Sell
            elif diff < 0:
                sell_turnover += abs(diff)
                sell_scrips += 1   # DP charged per scrip sold

        buy_value = buy_turnover * equity
        sell_value = sell_turnover * equity

        buy_cost = self.model.calculate(
            turnover_value=buy_value,
            side="buy",
            n_scrips=0
        )

        sell_cost = self.model.calculate(
            turnover_value=sell_value,
            side="sell",
            n_scrips=sell_scrips
        )

        return buy_cost + sell_cost
