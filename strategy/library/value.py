from typing import Dict, List
import logging

logger = logging.getLogger(__name__)


class ValueStrategy:
    def __init__(self, name: str = "value"):
        self.name = name
        self.params = {
            'max_pe': 30,
            'min_roe': 15,
            'min_dividend': 2
        }

    def select(self, financial_data: Dict) -> float:
        if not financial_data:
            return 0

        score = 0

        pe = financial_data.get('pe')
        if pe and pe > 0:
            if pe < 10:
                score += 30
            elif pe < 15:
                score += 25
            elif pe < 20:
                score += 20
            elif pe < self.params['max_pe']:
                score += 15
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

        dividend = financial_data.get('dividend_yield', 0)
        if dividend:
            if dividend > 5:
                score += 25
            elif dividend > 3:
                score += 20
            elif dividend > self.params['min_dividend']:
                score += 15

        pb = financial_data.get('pb')
        if pb and pb > 0:
            if pb < 1:
                score += 20
            elif pb < 2:
                score += 15
            elif pb < 3:
                score += 10

        return min(score, 100)


value_strategy = ValueStrategy()
