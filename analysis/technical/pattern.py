from typing import Dict, List
import pandas as pd
import numpy as np
import logging

logger = logging.getLogger(__name__)


class PatternRecognizer:
    PATTERNS = {
        'hammer': '锤子线',
        'inverted_hammer': '倒锤子线',
        'bullish_engulfing': '看涨吞没',
        'bearish_engulfing': '看跌吞没',
        'morning_star': '晨星',
        'evening_star': '暮星',
        'doji': '十字星',
        'morning_star_three': '早晨之星',
        'evening_star_three': '黄昏之星',
    }

    def recognize(self, df: pd.DataFrame) -> List[Dict]:
        if df.empty or len(df) < 3:
            return []

        patterns = []
        df = df.copy()
        df['body'] = df['close'] - df['open']
        df['upper_shadow'] = df['high'] - df[['close', 'open']].max(axis=1)
        df['lower_shadow'] = df[['close', 'open']].min(axis=1) - df['low']
        df['body_size'] = abs(df['body'])
        df['full_size'] = df['high'] - df['low']

        for i in range(len(df) - 1, max(len(df) - 4, -1), -1):
            if i < 1:
                break
            pattern = self._check_pattern(df, i)
            if pattern:
                patterns.append(pattern)

        return patterns

    def _check_pattern(self, df: pd.DataFrame, i: int) -> Dict:
        curr = df.iloc[i]
        prev = df.iloc[i - 1]

        body_ratio = curr['body_size'] / curr['full_size'] if curr['full_size'] > 0 else 0
        lower_shadow_ratio = curr['lower_shadow'] / curr['full_size'] if curr['full_size'] > 0 else 0
        upper_shadow_ratio = curr['upper_shadow'] / curr['full_size'] if curr['full_size'] > 0 else 0

        if curr['lower_shadow'] > curr['body_size'] * 2 and upper_shadow_ratio < 0.1:
            return {'name': 'hammer', 'name_cn': '锤子线', 'day': str(curr.get('trade_date', '')), 'signal': 'bullish'}

        if curr['upper_shadow'] > curr['body_size'] * 2 and lower_shadow_ratio < 0.1:
            return {'name': 'inverted_hammer', 'name_cn': '倒锤子线', 'day': str(curr.get('trade_date', '')), 'signal': 'bullish'}

        if body_ratio < 0.1:
            return {'name': 'doji', 'name_cn': '十字星', 'day': str(curr.get('trade_date', '')), 'signal': 'neutral'}

        if prev['body'] < 0 and curr['body'] > 0 and curr['close'] > prev['open'] and curr['open'] < prev['close']:
            return {'name': 'bullish_engulfing', 'name_cn': '看涨吞没', 'day': str(curr.get('trade_date', '')), 'signal': 'bullish'}

        if prev['body'] > 0 and curr['body'] < 0 and curr['close'] < prev['open'] and curr['open'] > prev['close']:
            return {'name': 'bearish_engulfing', 'name_cn': '看跌吞没', 'day': str(curr.get('trade_date', '')), 'signal': 'bearish'}

        return None


pattern_recognizer = PatternRecognizer()
