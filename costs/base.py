from abc import ABC, abstractmethod

class TransactionCostModel(ABC):

    @abstractmethod
    def calculate(self, turnover_value: float, side: str) -> float:
        raise NotImplementedError("Implement in subclass")
        """
        turnover_value : traded value in INR
        side           : 'buy' or 'sell'
        returns         total cost in INR
        """
        pass
