from typing import Dict, List, Optional
import pandas as pd
import logging

logger = logging.getLogger(__name__)


class StockScreener:
    def __init__(self):
        self.filters = {}

    def screen(
        self,
        stocks: List[Dict],
        criteria: Dict
    ) -> List[Dict]:
        if not stocks:
            return []

        results = []

        for stock in stocks:
            if self._match(stock, criteria):
                results.append(stock)

        return results

    def _match(self, stock: Dict, criteria: Dict) -> bool:
        for key, (op, value) in criteria.items():
            stock_value = stock.get(key)
            if stock_value is None:
                continue

            if op == '>':
                if not (stock_value > value):
                    return False
            elif op == '>=':
                if not (stock_value >= value):
                    return False
            elif op == '<':
                if not (stock_value < value):
                    return False
            elif op == '<=':
                if not (stock_value <= value):
                    return False
            elif op == '==':
                if stock_value != value:
                    return False
            elif op == 'between':
                if not (value[0] <= stock_value <= value[1]):
                    return False

        return True

    def screen_by_technical(self, stocks: List[Dict], pattern: str = None) -> List[Dict]:
        if pattern == 'ma多头':
            return [s for s in stocks if s.get('ma_signal') == 'bullish']

        elif pattern == '金叉':
            return [s for s in stocks if s.get('macd_cross') == 'golden']

        elif pattern == '突破':
            return [s for s in stocks if s.get('breakout')]

        elif pattern == '超卖':
            return [s for s in stocks if s.get('kdj_status') == 'oversold']

        return stocks

    def screen_by_financial(self, stocks: List[Dict], criteria: Dict = None) -> List[Dict]:
        if criteria is None:
            criteria = {
                'pe': ('>=', 0),
                'pe': ('<=', 50),
                'roe': ('>=', 10),
                'profit_growth': ('>=', 0),
            }

        return self.screen(stocks, criteria)

    def screen_by_volume(self, stocks: List[Dict], min_volume: float = 1e8) -> List[Dict]:
        return [s for s in stocks if s.get('amount', 0) >= min_volume]

    def screen_by_change(self, stocks: List[Dict], min_change: float = -5, max_change: float = 5) -> List[Dict]:
        return [
            s for s in stocks
            if min_change <= s.get('change_pct', 0) <= max_change
        ]


default_criteria = {
    'pe': ('between', [0, 50]),
    'roe': ('>=', 10),
    'profit_growth': ('>=', -20),
    'debt_ratio': ('<=', 70),
    'amount': ('>=', 1e8),
}


stock_screener = StockScreener()
