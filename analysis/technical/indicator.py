from typing import Dict, Optional, List
import pandas as pd
import numpy as np
from datetime import date, datetime
import logging
import yaml
import os
from pathlib import Path

logger = logging.getLogger(__name__)


class TechnicalIndicator:
    def __init__(self, config_path: str = None):
        if config_path is None:
            # proj_root = os.environ.get('MARKET_AGENT_ROOT', '/mnt/e/project/open_project/market_agent')
            # config_path = os.path.join(proj_root, 'config', 'strategies.yaml')
            PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
            config_path = PROJECT_ROOT / "config" / "strategies.yaml"
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f).get('technical', {})

    def calculate(self, df: pd.DataFrame) -> pd.DataFrame:
        if df.empty:
            return df

        df = df.copy()

        ma_periods = self.config.get('ma_periods', [5, 10, 20, 60, 120, 250])
        for period in ma_periods:
            df[f'ma{period}'] = df['close'].rolling(window=period, min_periods=1).mean()

        macd_config = self.config.get('macd', {'fast': 12, 'slow': 26, 'signal': 9})
        fast = macd_config['fast']
        slow = macd_config['slow']
        signal = macd_config['signal']
        ema_fast = df['close'].ewm(span=fast, adjust=False).mean()
        ema_slow = df['close'].ewm(span=slow, adjust=False).mean()
        df['dif'] = ema_fast - ema_slow
        df['dea'] = df['dif'].ewm(span=signal, adjust=False).mean()
        df['macd'] = (df['dif'] - df['dea']) * 2

        kdj_config = self.config.get('kdj', {'n': 9, 'm1': 3, 'm2': 3})
        low_n = df['low'].rolling(window=kdj_config['n'], min_periods=1).min()
        high_n = df['high'].rolling(window=kdj_config['n'], min_periods=1).max()
        rsv = (df['close'] - low_n) / (high_n - low_n) * 100
        df['k'] = rsv.ewm(alpha=1/kdj_config['m1'], adjust=False).mean()
        df['d'] = df['k'].ewm(alpha=1/kdj_config['m2'], adjust=False).mean()
        df['j'] = 3 * df['k'] - 2 * df['d']

        rsi_period = self.config.get('rsi_period', 14)
        delta = df['close'].diff()
        gain = delta.where(delta > 0, 0).rolling(window=rsi_period, min_periods=1).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=rsi_period, min_periods=1).mean()
        rs = gain / loss
        df['rsi'] = 100 - (100 / (1 + rs))

        boll_period = self.config.get('boll_period', 20)
        boll_std = self.config.get('boll_std', 2)
        df['boll_mid'] = df['close'].rolling(window=boll_period, min_periods=1).mean()
        std = df['close'].rolling(window=boll_period, min_periods=1).std()
        df['boll_upper'] = df['boll_mid'] + std * boll_std
        df['boll_lower'] = df['boll_mid'] - std * boll_std

        df['volume_ma5'] = df['volume'].rolling(window=5).mean()
        df['volume_ma20'] = df['volume'].rolling(window=20).mean()

        return df

    def get_latest(self, df: pd.DataFrame) -> Dict:
        if df.empty or len(df) < 2:
            return {}

        latest = df.iloc[-1]
        prev = df.iloc[-2]

        return {
            'ma5': latest.get('ma5'),
            'ma10': latest.get('ma10'),
            'ma20': latest.get('ma20'),
            'ma60': latest.get('ma60'),
            'dif': latest.get('dif'),
            'dea': latest.get('dea'),
            'macd': latest.get('macd'),
            'k': latest.get('k'),
            'd': latest.get('d'),
            'j': latest.get('j'),
            'rsi': latest.get('rsi'),
            'boll_upper': latest.get('boll_upper'),
            'boll_mid': latest.get('boll_mid'),
            'boll_lower': latest.get('boll_lower'),
            'macd_cross': self._check_macd_cross(df),
            'kdj_status': self._check_kdj_status(df),
            'trend': self._check_trend(df)
        }

    def _check_macd_cross(self, df: pd.DataFrame) -> str:
        if len(df) < 2:
            return 'none'
        curr = df.iloc[-1]
        prev = df.iloc[-2]
        if pd.isna(curr.get('dif')) or pd.isna(curr.get('dea')):
            return 'none'
        if pd.isna(prev.get('dif')) or pd.isna(prev.get('dea')):
            return 'none'
        if prev['dif'] <= prev['dea'] and curr['dif'] > curr['dea']:
            return 'golden'  # 金叉
        elif prev['dif'] >= prev['dea'] and curr['dif'] < curr['dea']:
            return 'death'  # 死叉
        return 'none'

    def _check_kdj_status(self, df: pd.DataFrame) -> str:
        if len(df) < 2:
            return 'none'
        latest = df.iloc[-1]
        k = latest.get('k')
        d = latest.get('d')
        if pd.isna(k) or pd.isna(d):
            return 'none'
        if k < 20:
            return 'oversold'
        elif k > 80:
            return 'overbought'
        elif k > d and not pd.isna(df.iloc[-2].get('k')) and df.iloc[-2]['k'] <= df.iloc[-2]['d']:
            return 'golden'
        elif k < d and not pd.isna(df.iloc[-2].get('k')) and df.iloc[-2]['k'] >= df.iloc[-2]['d']:
            return 'death'
        return 'middle'

    def _check_trend(self, df: pd.DataFrame) -> str:
        if len(df) < 20:
            return 'unknown'
        if 'ma5' not in df.columns or 'ma20' not in df.columns:
            return 'unknown'

        ma5 = df['ma5'].iloc[-1]
        ma20 = df['ma20'].iloc[-1]
        ma60 = df['ma60'].iloc[-1] if 'ma60' in df.columns and not pd.isna(df['ma60'].iloc[-1]) else ma20
        close = df['close'].iloc[-1]

        if ma5 is None or ma20 is None or pd.isna(ma5) or pd.isna(ma20):
            return 'unknown'

        if ma5 > ma20 and ma20 >= ma60 and close > ma5:
            return 'upstrong'
        elif ma5 > ma20 and close > ma20:
            return 'up'
        elif ma5 < ma20 and ma20 <= ma60 and close < ma5:
            return 'downstrong'
        elif ma5 < ma20 and close < ma20:
            return 'down'
        return 'sideways'


tech_indicator = TechnicalIndicator()
