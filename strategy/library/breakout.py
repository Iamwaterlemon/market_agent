from typing import Dict, List
import pandas as pd
import logging

logger = logging.getLogger(__name__)


class BreakoutStrategy:
    def __init__(self, name: str = "breakout"):
        self.name = name
        self.params = {
            'lookback_period': 20,
            'volume_threshold': 1.5,
            'min_increase': 3
        }

    def select(self, df: pd.DataFrame) -> float:
        if df.empty or len(df) < 30:
            return 0

        score = 0

        recent_high = df['high'].rolling(self.params['lookback_period']).max().iloc[-2]
        current_close = df['close'].iloc[-1]

        if current_close > recent_high:
            score += 40

        volume_ma20 = df['volume'].rolling(20).mean().iloc[-1]
        if df['volume'].iloc[-1] > volume_ma20 * self.params['volume_threshold']:
            score += 20

        close_change = (current_close - df['close'].iloc[-2]) / df['close'].iloc[-2] * 100
        if close_change > self.params['min_increase']:
            score += 20
        elif close_change > 0:
            score += 10

        ma20 = df['close'].rolling(20).mean().iloc[-1]
        if current_close > ma20:
            score += 20

        return min(score, 100)


breakout_strategy = BreakoutStrategy()
