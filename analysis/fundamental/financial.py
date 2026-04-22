from typing import Dict, List, Optional
import pandas as pd
import logging

logger = logging.getLogger(__name__)


class FinancialAnalyzer:
    def analyze(self, financial_data: Dict) -> Dict:
        if not financial_data:
            return {'score': 50, 'signal': 'unknown'}

        score = 0

        profit_growth = financial_data.get('profit_growth', 0)
        if profit_growth:
            if profit_growth > 50:
                score += 25
            elif profit_growth > 30:
                score += 20
            elif profit_growth > 15:
                score += 15
            elif profit_growth > 0:
                score += 10

        revenue_growth = financial_data.get('revenue_growth', 0)
        if revenue_growth:
            if revenue_growth > 30:
                score += 20
            elif revenue_growth > 15:
                score += 15
            elif revenue_growth > 5:
                score += 10

        gross_margin = financial_data.get('gross_margin', 0)
        if gross_margin:
            if gross_margin > 40:
                score += 20
            elif gross_margin > 30:
                score += 15
            elif gross_margin > 20:
                score += 10

        net_margin = financial_data.get('net_margin', 0)
        if net_margin:
            if net_margin > 15:
                score += 15
            elif net_margin > 10:
                score += 10
            elif net_margin > 5:
                score += 5

        debt_ratio = financial_data.get('debt_ratio', 0)
        if debt_ratio:
            if debt_ratio < 30:
                score += 10
            elif debt_ratio < 50:
                score += 5
            elif debt_ratio > 70:
                score -= 10

        signal = 'buy' if score >= 65 else 'watch' if score >= 40 else 'avoid'

        return {
            'score': min(score, 100),
            'profit_growth': profit_growth,
            'revenue_growth': revenue_growth,
            'gross_margin': gross_margin,
            'net_margin': net_margin,
            'debt_ratio': debt_ratio,
            'signal': signal
        }

    def compare_industry(self, code: str, financial_data: Dict, industry_avg: Dict) -> Dict:
        if not financial_data or not industry_avg:
            return {}

        comparison = {}

        for key in ['roe', 'profit_growth', 'revenue_growth', 'gross_margin']:
            company_val = financial_data.get(key, 0)
            industry_val = industry_avg.get(key, 0)
            if industry_val and company_val > industry_val:
                comparison[key] = 'above'
            elif industry_val and company_val < industry_val:
                comparison[key] = 'below'
            else:
                comparison[key] = 'equal'

        above_count = sum(1 for v in comparison.values() if v == 'above')
        below_count = sum(1 for v in comparison.values() if v == 'below')

        return {
            'comparison': comparison,
            'above_count': above_count,
            'below_count': below_count,
            'overall': 'outperform' if above_count > below_count else 'underperform'
        }


financial_analyzer = FinancialAnalyzer()
