from typing import Dict, List
import logging

logger = logging.getLogger(__name__)


class IndustryRotationStrategy:
    def __init__(self, name: str = "industry_rotation"):
        self.name = name

    def analyze(self, industry_data: List[Dict]) -> List[Dict]:
        if not industry_data:
            return []

        scored = []
        for ind in industry_data:
            score = 0
            code = ind.get('code', '')
            name = ind.get('name', '')
            change = ind.get('change_pct', 0)
            volume = ind.get('volume_ratio', 1)

            if change > 3:
                score += 30
            elif change > 0:
                score += 15
            elif change < -3:
                score -= 20

            if volume > 2:
                score += 20
            elif volume > 1.5:
                score += 10

            score += ind.get('fund_flow', 0) / 1e8

            scored.append({
                'code': code,
                'name': name,
                'score': score,
                'change': change,
                'volume': volume
            })

        scored.sort(key=lambda x: x['score'], reverse=True)
        return scored[:5]


industry_rotation_strategy = IndustryRotationStrategy()
