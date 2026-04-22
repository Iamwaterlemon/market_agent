from typing import Dict, List, Optional
from datetime import datetime, date, timedelta
import pandas as pd
import numpy as np
import logging
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class Trade:
    code: str
    date: str
    action: str
    price: float
    quantity: int
    commission: float = 0


@dataclass
class Position:
    code: str
    quantity: int
    avg_price: float
    entry_date: str


@dataclass
class BacktestResult:
    initial_capital: float
    final_value: float
    total_return: float
    total_return_pct: float
    trades: List[Trade] = field(default_factory=list)
    positions: List[Position] = field(default_factory=list)
    daily_values: List[Dict] = field(default_factory=list)
    max_drawdown: float = 0
    sharpe_ratio: float = 0
    win_rate: float = 0
    profit_factor: float = 0


class BacktestEngine:
    def __init__(
        self,
        initial_capital: float = 1000000,
        commission_rate: float = 0.0003,
        slippage: float = 0.001,
        stamp_tax: float = 0.001
    ):
        self.initial_capital = initial_capital
        self.commission_rate = commission_rate
        self.slippage = slippage
        self.stamp_tax = stamp_tax

        self.cash = initial_capital
        self.positions: Dict[str, Position] = {}
        self.trades: List[Trade] = []
        self.daily_values: List[Dict] = []

    def buy(self, code: str, date: str, price: float, quantity: int = None, amount: float = None):
        if quantity is None and amount is None:
            return False

        price = price * (1 + self.slippage)

        if amount:
            quantity = int(amount / price / 100) * 100
        else:
            quantity = int(quantity / 100) * 100

        cost = price * quantity
        commission = cost * self.commission_rate
        total_cost = cost + commission

        if total_cost > self.cash:
            quantity = int(self.cash / (price * (1 + self.commission_rate)) / 100) * 100
            if quantity < 100:
                return False
            cost = price * quantity
            commission = cost * self.commission_rate
            total_cost = cost + commission

        self.cash -= total_cost

        if code in self.positions:
            pos = self.positions[code]
            total_cost_pos = pos.avg_price * pos.quantity + cost
            pos.quantity += quantity
            pos.avg_price = total_cost_pos / pos.quantity
        else:
            self.positions[code] = Position(code, quantity, price, date)

        self.trades.append(Trade(code, date, 'buy', price, quantity, commission))
        return True

    def sell(self, code: str, date: str, price: float, quantity: int = None):
        if code not in self.positions:
            return False

        pos = self.positions[code]
        if quantity is None or quantity >= pos.quantity:
            quantity = pos.quantity

        price = price * (1 - self.slippage)
        proceeds = price * quantity
        commission = proceeds * self.commission_rate
        tax = proceeds * self.stamp_tax
        total_proceeds = proceeds - commission - tax

        self.cash += total_proceeds

        pos.quantity -= quantity
        if pos.quantity <= 0:
            del self.positions[code]

        self.trades.append(Trade(code, date, 'sell', price, quantity, commission + tax))
        return True

    def get_position_value(self, code: str, current_price: float) -> float:
        if code not in self.positions:
            return 0
        return self.positions[code].quantity * current_price

    def get_total_value(self, prices: Dict[str, float]) -> float:
        total = self.cash
        for code, pos in self.positions.items():
            price = prices.get(code, pos.avg_price)
            total += pos.quantity * price
        return total

    def record_daily(self, date: str, prices: Dict[str, float]):
        total_value = self.get_total_value(prices)
        self.daily_values.append({
            'date': date,
            'cash': self.cash,
            'position_value': total_value - self.cash,
            'total_value': total_value,
            'positions': len(self.positions)
        })

    def run(
        self,
        signals: List[Dict],
        price_data: Dict[str, pd.DataFrame],
        start_date: str,
        end_date: str,
        strategy_config: Dict = None
    ) -> BacktestResult:
        if strategy_config is None:
            strategy_config = {}

        rebalance_freq = strategy_config.get('rebalance_freq', 5)
        max_positions = strategy_config.get('max_positions', 10)
        stop_loss_pct = strategy_config.get('stop_loss_pct', -0.07)
        stop_profit_pct = strategy_config.get('stop_profit_pct', 0.15)

        dates = pd.date_range(start=start_date, end=end_date, freq='D')
        dates = [d for d in dates if d.weekday() < 5]

        signals_by_date = {}
        for sig in signals:
            sig_date = sig.get('date')
            if sig_date:
                if sig_date not in signals_by_date:
                    signals_by_date[sig_date] = []
                signals_by_date[sig_date].append(sig)

        for i, d in enumerate(dates):
            date_str = d.strftime('%Y-%m-%d')
            prices = {}

            for code in price_data:
                df = price_data[code]
                row = df[df['trade_date'] == d]
                if not row.empty:
                    prices[code] = float(row.iloc[0]['close'])

            self.record_daily(date_str, prices)

            if date_str in signals_by_date:
                for sig in signals_by_date[date_str]:
                    code = sig['code']
                    action = sig.get('action', 'buy')
                    price = prices.get(code)

                    if not price:
                        continue

                    if action == 'buy' and len(self.positions) < max_positions:
                        self.buy(code, date_str, price, amount=self.cash / max_positions)

            for code, pos in list(self.positions.items()):
                if code in prices:
                    price = prices[code]
                    pnl_pct = (price - pos.avg_price) / pos.avg_price

                    if pnl_pct <= stop_loss_pct or (pnl_pct >= stop_profit_pct and i > 20):
                        self.sell(code, date_str, price)

        final_value = self.get_total_value(
            {code: price_data[code]['close'].iloc[-1] for code in price_data if not price_data[code].empty}
        )

        return self._calculate_metrics(final_value)

    def _calculate_metrics(self, final_value: float) -> BacktestResult:
        total_return = final_value - self.initial_capital
        total_return_pct = total_return / self.initial_capital

        df = pd.DataFrame(self.daily_values)
        if not df.empty:
            df['cummax'] = df['total_value'].cummax()
            df['drawdown'] = (df['total_value'] - df['cummax']) / df['cummax']
            max_drawdown = df['drawdown'].min()

            df['returns'] = df['total_value'].pct_change()
            sharpe_ratio = df['returns'].mean() / df['returns'].std() * np.sqrt(252) if df['returns'].std() > 0 else 0
        else:
            max_drawdown = 0
            sharpe_ratio = 0

        buy_trades = [t for t in self.trades if t.action == 'buy']
        sell_trades = [t for t in self.trades if t.action == 'sell']

        wins = 0
        losses = 0
        win_amount = 0
        loss_amount = 0

        buy_by_code = {}
        for t in buy_trades:
            if t.code not in buy_by_code:
                buy_by_code[t.code] = []
            buy_by_code[t.code].append(t)

        for t in sell_trades:
            if t.code in buy_by_code and buy_by_code[t.code]:
                buy_t = buy_by_code[t.code].pop(0)
                profit = (t.price - buy_t.price) * t.quantity
                if profit > 0:
                    wins += 1
                    win_amount += profit
                else:
                    losses += 1
                    loss_amount += abs(profit)

        win_rate = wins / (wins + losses) if (wins + losses) > 0 else 0
        profit_factor = win_amount / loss_amount if loss_amount > 0 else 0

        return BacktestResult(
            initial_capital=self.initial_capital,
            final_value=final_value,
            total_return=total_return,
            total_return_pct=total_return_pct,
            trades=self.trades,
            positions=list(self.positions.values()),
            daily_values=self.daily_values,
            max_drawdown=max_drawdown,
            sharpe_ratio=sharpe_ratio,
            win_rate=win_rate,
            profit_factor=profit_factor
        )


backtest_engine = BacktestEngine()
