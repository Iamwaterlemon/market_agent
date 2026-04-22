from typing import Dict, List, Optional
from datetime import datetime, date, timedelta
from dataclasses import dataclass, field
import logging

logger = logging.getLogger(__name__)


@dataclass
class SimOrder:
    order_id: str
    code: str
    action: str
    order_type: str
    price: float
    quantity: int
    status: str = 'pending'
    filled_price: float = 0
    filled_quantity: int = 0
    created_at: str = ''
    filled_at: str = ''


@dataclass
class SimPosition:
    code: str
    quantity: int
    avg_price: float
    entry_date: str


class TradingSimulator:
    def __init__(self, initial_capital: float = 1000000):
        self.initial_capital = initial_capital
        self.cash = initial_capital
        self.positions: Dict[str, SimPosition] = {}
        self.orders: List[SimOrder] = []
        self.order_id = 0
        self.trades: List[Dict] = []
        self.daily_log: List[Dict] = []

    def create_order(self, code: str, action: str, order_type: str, price: float, quantity: int) -> SimOrder:
        self.order_id += 1
        order = SimOrder(
            order_id=str(self.order_id),
            code=code,
            action=action,
            order_type=order_type,
            price=price,
            quantity=quantity,
            created_at=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        )
        self.orders.append(order)
        return order

    def buy_market(self, code: str, quantity: int, current_price: float) -> bool:
        cost = current_price * quantity * 1.0003
        if cost > self.cash:
            quantity = int(self.cash / current_price / 1.0003 / 100) * 100

        if quantity < 100:
            return False

        cost = current_price * quantity * 1.0003
        self.cash -= cost

        if code in self.positions:
            pos = self.positions[code]
            total_cost = pos.avg_price * pos.quantity + current_price * quantity
            pos.quantity += quantity
            pos.avg_price = total_cost / pos.quantity
        else:
            self.positions[code] = SimPosition(code, quantity, current_price, datetime.now().strftime('%Y-%m-%d'))

        self.trades.append({
            'date': datetime.now().strftime('%Y-%m-%d'),
            'action': 'buy',
            'code': code,
            'price': current_price,
            'quantity': quantity,
            'amount': cost
        })

        logger.info(f"BUY {code} {quantity}@{current_price}")
        return True

    def sell_market(self, code: str, quantity: int, current_price: float) -> bool:
        if code not in self.positions:
            return False

        pos = self.positions[code]
        if quantity > pos.quantity:
            quantity = pos.quantity

        proceeds = current_price * quantity * 0.9987
        self.cash += proceeds

        pos.quantity -= quantity
        if pos.quantity <= 0:
            del self.positions[code]

        self.trades.append({
            'date': datetime.now().strftime('%Y-%m-%d'),
            'action': 'sell',
            'code': code,
            'price': current_price,
            'quantity': quantity,
            'amount': proceeds
        })

        logger.info(f"SELL {code} {quantity}@{current_price}")
        return True

    def get_total_value(self, prices: Dict[str, float]) -> float:
        total = self.cash
        for code, pos in self.positions.items():
            price = prices.get(code, pos.avg_price)
            total += pos.quantity * price
        return total

    def get_positions_value(self, prices: Dict[str, float]) -> Dict:
        result = {}
        for code, pos in self.positions.items():
            current_price = prices.get(code, pos.avg_price)
            cost = pos.avg_price * pos.quantity
            market_value = current_price * pos.quantity
            profit = market_value - cost
            profit_pct = profit / cost * 100 if cost > 0 else 0
            result[code] = {
                'quantity': pos.quantity,
                'avg_price': pos.avg_price,
                'current_price': current_price,
                'market_value': market_value,
                'cost': cost,
                'profit': profit,
                'profit_pct': profit_pct
            }
        return result

    def get_summary(self, prices: Dict[str, float]) -> Dict:
        total_value = self.get_total_value(prices)
        positions_value = self.get_positions_value(prices)

        total_profit = sum(p['profit'] for p in positions_value.values())
        total_cost = sum(p['cost'] for p in positions_value.values())
        total_profit_pct = total_profit / total_cost * 100 if total_cost > 0 else 0

        return {
            'cash': self.cash,
            'positions_value': sum(p['market_value'] for p in positions_value.values()),
            'total_value': total_value,
            'initial_capital': self.initial_capital,
            'total_profit': total_profit,
            'total_profit_pct': total_profit_pct,
            'positions_count': len(self.positions),
            'positions': positions_value
        }

    def auto_trade(self, signals: List[Dict], prices: Dict[str, float], max_positions: int = 5):
        for sig in signals:
            code = sig.get('code')
            action = sig.get('action')
            price = prices.get(code)

            if not price or len(self.positions) >= max_positions:
                continue

            if action == 'buy' and code not in self.positions:
                amount = self.cash / (max_positions - len(self.positions))
                quantity = int(amount / price / 100) * 100
                if quantity >= 100:
                    self.buy_market(code, quantity, price)

            elif action == 'sell' and code in self.positions:
                self.sell_market(code, self.positions[code].quantity, price)

    def record_daily(self, date: str, prices: Dict[str, float]):
        summary = self.get_summary(prices)
        summary['date'] = date
        self.daily_log.append(summary)


simulator = TradingSimulator()
