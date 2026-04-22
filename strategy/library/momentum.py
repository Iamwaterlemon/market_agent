from typing import Dict, List
import logging

logger = logging.getLogger(__name__)


class MomentumStrategy:
    def __init__(self, name: str = "momentum"):
        self.name = name
        self.params = {
            'ma_periods': [5, 10, 20],
            'volume_threshold': 1.5,
            'min_gain': 5
        }

    def select(self, df, stock_info: Dict = None) -> float:
        import pandas as pd

        if df.empty or len(df) < 20:
            return 0

        ma5 = df['close'].rolling(5).mean()
        ma10 = df['close'].rolling(10).mean()
        ma20 = df['close'].rolling(20).mean()

        score = 0

        if ma5.iloc[-1] > ma10.iloc[-1] > ma20.iloc[-1]:
            score += 30

        if df['close'].iloc[-1] > ma5.iloc[-1]:
            score += 20

        volume_ma20 = df['volume'].rolling(20).mean()
        if df['volume'].iloc[-1] > volume_ma20.iloc[-1] * self.params['volume_threshold']:
            score += 15

        recent_change = (df['close'].iloc[-1] - df['close'].iloc[-5]) / df['close'].iloc[-5] * 100
        if recent_change > self.params['min_gain']:
            score += 20
        elif recent_change > 0:
            score += 10

        if df['close'].iloc[-1] > df['close'].rolling(20).max().iloc[-2]:
            score += 15

        return min(score, 100)


momentum_strategy = MomentumStrategy()
