from typing import Dict, Optional
import pandas as pd
import logging
import yaml
import os

logger = logging.getLogger(__name__)


class SupplyDemandAnalyzer:
    def __init__(self, config_path: str = None):
        if config_path is None:
            proj_root = os.environ.get('MARKET_AGENT_ROOT', '/mnt/e/project/open_project/market_agent')
            config_path = os.path.join(proj_root, 'config', 'strategies.yaml')
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f).get('supply_demand', {})

        self.max_free_shares = self.config.get('max_free_shares', 1_000_000_000)
        self.min_free_shares = self.config.get('min_free_shares', 10_000_000)
        self.max_shareholders = self.config.get('max_shareholders', 50000)
        self.min_turnover = self.config.get('min_turnover', 1.0)
        self.max_turnover = self.config.get('max_turnover', 30.0)

        self.scarcity_weight = self.config.get('scarcity_score_weight', 0.4)
        self.liquidity_weight = self.config.get('liquidity_score_weight', 0.3)
        self.demand_weight = self.config.get('demand_score_weight', 0.3)

    def analyze(self, stock_data: Dict) -> Dict:
        if not stock_data:
            return {'score': 50, 'level': 'unknown'}

        scarcity_score = self._calc_scarcity_score(stock_data)
        liquidity_score = self._calc_liquidity_score(stock_data)
        demand_score = self._calc_demand_score(stock_data)

        total_score = (
            scarcity_score * self.scarcity_weight +
            liquidity_score * self.liquidity_weight +
            demand_score * self.demand_weight
        )

        level = self._get_level(total_score)

        return {
            'score': round(total_score, 2),
            'level': level,
            'scarcity_score': round(scarcity_score, 2),
            'liquidity_score': round(liquidity_score, 2),
            'demand_score': round(demand_score, 2),
            'free_shares': stock_data.get('free_shares'),
            'shareholders': stock_data.get('shareholders'),
            'turnover_rate': stock_data.get('turnover_rate'),
        }

    def _calc_scarcity_score(self, stock_data: Dict) -> float:
        score = 50

        free_shares = stock_data.get('free_shares')
        if free_shares and free_shares > 0:
            if free_shares < 50_000_000:
                score += 30
            elif free_shares < 100_000_000:
                score += 20
            elif free_shares < 500_000_000:
                score += 10
            elif free_shares > self.max_free_shares:
                score -= 20

        shareholders = stock_data.get('shareholders')
        if shareholders and shareholders > 0:
            if shareholders < 10000:
                score += 20
            elif shareholders < 30000:
                score += 10
            elif shareholders > self.max_shareholders:
                score -= 15

        return max(0, min(100, score))

    def _calc_liquidity_score(self, stock_data: Dict) -> float:
        score = 50

        turnover = stock_data.get('turnover_rate', 0)
        if turnover and turnover > 0:
            try:
                if self.min_turnover <= turnover <= 10:
                    score += 30
                elif 10 < turnover <= 20:
                    score += 20
                elif turnover > 20:
                    score += 10
                elif turnover < self.min_turnover:
                    score -= 20
            except:
                pass

        volume = stock_data.get('daily_volume', 0)
        if volume and volume > 0:
            try:
                if volume > 100_000_000:
                    score += 15
                elif volume > 50_000_000:
                    score += 10
            except:
                pass

        return max(0, min(100, score))

    def _calc_demand_score(self, stock_data: Dict) -> float:
        score = 50

        change_pct = stock_data.get('change_pct', 0)
        if change_pct > 0:
            score += min(change_pct * 2, 20)
        elif change_pct < -5:
            score += 10

        hot_rank = stock_data.get('hot_rank', 0)
        if hot_rank > 0:
            if hot_rank <= 10:
                score += 25
            elif hot_rank <= 30:
                score += 15
            elif hot_rank <= 50:
                score += 5

        attention = stock_data.get('attention', 0)
        if attention:
            score += min(attention / 1000, 15)

        return max(0, min(100, score))

    def _get_level(self, score: float) -> str:
        if score >= 80:
            return 'excellent'
        elif score >= 65:
            return 'good'
        elif score >= 50:
            return 'normal'
        elif score >= 35:
            return 'weak'
        else:
            return 'poor'

    def batch_analyze(self, stocks_data: list) -> list:
        results = []
        for stock in stocks_data:
            result = self.analyze(stock)
            result['code'] = stock.get('code')
            results.append(result)
        return sorted(results, key=lambda x: x['score'], reverse=True)


supply_demand_analyzer = SupplyDemandAnalyzer()
