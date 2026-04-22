from typing import Dict, Optional
import pandas as pd
import numpy as np
import logging
import yaml
import os

logger = logging.getLogger(__name__)


class ValuationAnalyzer:
    def __init__(self, config_path: str = None):
        if config_path is None:
            proj_root = os.environ.get('MARKET_AGENT_ROOT', '/mnt/e/project/open_project/market_agent')
            config_path = os.path.join(proj_root, 'config', 'strategies.yaml')
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f).get('fundamental', {})

    def analyze(self, financial_data: Dict, current_price: float = None) -> Dict:
        if not financial_data:
            return {'score': 50, 'signal': 'unknown'}

        score = 0

        pe = financial_data.get('pe')
        if pe and pe > 0:
            if pe < 10:
                score += 25
            elif pe < 20:
                score += 20
            elif pe < 30:
                score += 15
            elif pe < 50:
                score += 10
            else:
                score += 5

        pb = financial_data.get('pb')
        if pb and pb > 0:
            if pb < 1:
                score += 20
            elif pb < 2:
                score += 15
            elif pb < 3:
                score += 10
            else:
                score += 5

        roe = financial_data.get('roe', 0)
        if roe:
            if roe > 20:
                score += 25
            elif roe > 15:
                score += 20
            elif roe > 10:
                score += 15
            elif roe > 5:
                score += 10

        dividend = financial_data.get('dividend_yield')
        if dividend:
            if dividend > 5:
                score += 20
            elif dividend > 3:
                score += 15
            elif dividend > 2:
                score += 10
            elif dividend > 1:
                score += 5

        min_pe = self.config.get('min_pe', 0)
        max_pe = self.config.get('max_pe', 50)
        pe_acceptable = (pe and pe > min_pe and pe < max_pe) if pe else True

        signal = 'buy' if score >= 70 and pe_acceptable else 'watch' if score >= 50 else 'avoid'

        return {
            'score': min(score, 100),
            'pe': pe,
            'pb': pb,
            'roe': roe,
            'dividend_yield': dividend,
            'pe_acceptable': pe_acceptable,
            'signal': signal
        }

    def get_pe_percentile(self, code: str, pe: float) -> Optional[float]:
        return None


valuation_analyzer = ValuationAnalyzer()
