from costs.equity_delivery import EquityDeliveryCost


class CostEngine:
    def __init__(self):
        self.model = EquityDeliveryCost()

    def calculate_portfolio_cost(self, prev_weights, new_weights, equity):
        buy_turnover = 0.0
        sell_turnover = 0.0

        symbols = set(prev_weights.keys()) | set(new_weights.keys())

        for sym in symbols:
            prev_w = prev_weights.get(sym, 0.0)
            new_w = new_weights.get(sym, 0.0)

            diff = new_w - prev_w
            if diff > 0:
                buy_turnover += diff
            elif diff < 0:
                sell_turnover += abs(diff)

        buy_value = buy_turnover * equity
        sell_value = sell_turnover * equity

        buy_cost = self.model.calculate(buy_value, side="buy")
        sell_cost = self.model.calculate(sell_value, side="sell")

        return buy_cost + sell_cost
