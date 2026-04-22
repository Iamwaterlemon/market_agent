from typing import Dict, List, Optional
from datetime import datetime, date
import logging

logger = logging.getLogger(__name__)


class Portfolio:
    def __init__(self, initial_capital: float = 1000000):
        self.initial_capital = initial_capital
        self.positions: Dict[str, Dict] = {}
        self.cash = initial_capital
        self.history: List[Dict] = []

    def add_position(self, code: str, price: float, quantity: int, entry_date: str = None) -> bool:
        if entry_date is None:
            entry_date = datetime.now().strftime('%Y-%m-%d')

        cost = price * quantity

        if cost > self.cash:
            logger.warning(f"Insufficient cash for {code}")
            return False

        if code in self.positions:
            existing = self.positions[code]
            new_quantity = existing['quantity'] + quantity
            new_cost = existing['cost'] * existing['quantity'] + cost
            avg_price = new_cost / new_quantity

            self.positions[code] = {
                'quantity': new_quantity,
                'avg_price': avg_price,
                'cost': new_cost,
                'entry_date': existing['entry_date']
            }
        else:
            self.positions[code] = {
                'quantity': quantity,
                'avg_price': price,
                'cost': cost,
                'entry_date': entry_date
            }

        self.cash -= cost
        self.history.append({
            'action': 'buy',
            'code': code,
            'price': price,
            'quantity': quantity,
            'date': entry_date
        })

        return True

    def close_position(self, code: str, price: float, quantity: int = None) -> bool:
        if code not in self.positions:
            logger.warning(f"No position for {code}")
            return False

        position = self.positions[code]

        if quantity is None or quantity >= position['quantity']:
            quantity = position['quantity']

        sale_value = price * quantity
        self.cash += sale_value

        if quantity >= position['quantity']:
            del self.positions[code]
        else:
            position['quantity'] -= quantity
            position['cost'] -= price * quantity

        self.history.append({
            'action': 'sell',
            'code': code,
            'price': price,
            'quantity': quantity,
            'date': datetime.now().strftime('%Y-%m-%d')
        })

        return True

    def get_position(self, code: str) -> Optional[Dict]:
        return self.positions.get(code)

    def get_all_positions(self) -> Dict[str, Dict]:
        return self.positions

    def get_total_value(self, prices: Dict[str, float] = None) -> float:
        total = self.cash

        for code, pos in self.positions.items():
            if prices and code in prices:
                current_price = prices[code]
            else:
                current_price = pos['avg_price']

            total += pos['quantity'] * current_price

        return total

    def get_position_pct(self, code: str, prices: Dict[str, float] = None) -> float:
        total_value = self.get_total_value(prices)
        if total_value == 0:
            return 0

        code_value = 0
        if code in self.positions:
            pos = self.positions[code]
            price = prices.get(code, pos['avg_price']) if prices else pos['avg_price']
            code_value = pos['quantity'] * price

        return code_value / total_value

    def get_returns(self, prices: Dict[str, float] = None) -> Dict:
        current_value = self.get_total_value(prices)
        returns = current_value - self.initial_capital
        returns_pct = returns / self.initial_capital if self.initial_capital > 0 else 0

        return {
            'total_value': current_value,
            'initial_capital': self.initial_capital,
            'returns': returns,
            'returns_pct': returns_pct
        }

    def rebalance(self, target_weights: Dict[str, float], prices: Dict[str, float]) -> List[Dict]:
        trades = []

        total_value = self.get_total_value(prices)

        for code, target_pct in target_weights.items():
            current_pct = self.get_position_pct(code, prices)
            diff = target_pct - current_pct

            if abs(diff) < 0.01:
                continue

            price = prices.get(code)
            if not price:
                continue

            if diff > 0:
                quantity = int(total_value * diff / price / 100) * 100
                if quantity > 0:
                    self.add_position(code, price, quantity)
                    trades.append({'action': 'buy', 'code': code, 'quantity': quantity})
            else:
                quantity = int(total_value * abs(diff) / price / 100) * 100
                if quantity > 0:
                    self.close_position(code, price, quantity)
                    trades.append({'action': 'sell', 'code': code, 'quantity': quantity})

        return trades


portfolio = Portfolio()
