from typing import Dict, Optional
import pandas as pd
import numpy as np
import logging

logger = logging.getLogger(__name__)


class TrendAnalyzer:
    def analyze(self, df: pd.DataFrame) -> Dict:
        if df.empty or len(df) < 20:
            return {'trend': 'unknown', 'strength': 0, 'signal': 'none'}

        ma5 = df['close'].rolling(5, min_periods=1).mean()
        ma10 = df['close'].rolling(10, min_periods=1).mean()
        ma20 = df['close'].rolling(20, min_periods=1).mean()
        ma60 = df['close'].rolling(60, min_periods=1).mean()

        latest_close = df['close'].iloc[-1]
        latest_ma5 = ma5.iloc[-1]
        latest_ma10 = ma10.iloc[-1]
        latest_ma20 = ma20.iloc[-1]
        latest_ma60 = ma60.iloc[-1]

        trend_scores = []

        if latest_ma5 > latest_ma10 and latest_ma10 > latest_ma20 and latest_ma20 > latest_ma60:
            trend_scores.append(100)
        elif latest_ma5 > latest_ma20:
            trend_scores.append(60)
        elif latest_ma5 < latest_ma20:
            trend_scores.append(-60)
        else:
            trend_scores.append(0)

        if latest_close > latest_ma5:
            trend_scores.append(20)
        elif latest_close < latest_ma5:
            trend_scores.append(-20)

        slope_ma20 = (latest_ma20 - ma20.iloc[-5]) / ma20.iloc[-5] * 100 if len(ma20) >= 5 else 0
        if slope_ma20 > 2:
            trend_scores.append(20)
        elif slope_ma20 < -2:
            trend_scores.append(-20)

        vol_ma20 = df['volume'].rolling(20, min_periods=1).mean().iloc[-1]
        if df['volume'].iloc[-1] > vol_ma20 * 1.5:
            trend_scores.append(10)

        strength = np.mean(trend_scores)
        trend = 'upstrong' if strength > 50 else 'up' if strength > 10 else 'down' if strength < -10 else 'downstrong' if strength < -50 else 'sideways'

        signal = 'buy' if trend in ['upstrong', 'up'] and strength > 30 else 'sell' if trend in ['downstrong', 'down'] and strength < -30 else 'watch'

        return {
            'trend': trend,
            'strength': round(strength, 2),
            'signal': signal,
            'slope_ma20': round(slope_ma20, 2),
            'close_above_ma5': latest_close > latest_ma5,
            'volume_break': df['volume'].iloc[-1] > vol_ma20 * 1.5
        }

    def get_support_resistance(self, df: pd.DataFrame) -> Dict:
        if df.empty or len(df) < 20:
            return {}

        recent_highs = df['high'].rolling(10, min_periods=1).max().iloc[-1]
        recent_lows = df['low'].rolling(10, min_periods=1).min().iloc[-1]

        return {
            'resistance': round(recent_highs, 2),
            'support': round(recent_lows, 2),
            'close': round(df['close'].iloc[-1], 2)
        }


trend_analyzer = TrendAnalyzer()
