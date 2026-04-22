from typing import Dict, List
import logging

logger = logging.getLogger(__name__)


class UndervaluedDetector:
    SIGNALS = {
        'low_discussion': {'name': '冷门股', 'weight': '讨论少但基本面好'},
        'reverse_opinion': {'name': '逆向观点', 'weight': '少数看多'},
        'high_dividend': {'name': '高股息', 'weight': '高股息被忽视'},
        'institutional_neglect': {'name': '机构低覆盖', 'weight': '研报覆盖少'},
        'negative_sentiment': {'name': '过度悲观', 'weight': '市场过度悲观可能反转'},
    }

    def detect(self, stock_data: Dict, social_data: Dict) -> List[Dict]:
        signals = []

        post_count = social_data.get('post_count', 0)
        sentiment_ratio = social_data.get('bullish_ratio', 1)
        financial_score = stock_data.get('financial_score', 50)

        if post_count < 30 and financial_score > 60:
            signals.append({
                'type': 'low_discussion',
                'name': '冷门股',
                'level': 'high',
                'description': f'讨论量仅{post_count}，但基本面评分{financial_score}'
            })

        if 0 < post_count < 50 and sentiment_ratio > 3:
            signals.append({
                'type': 'reverse_opinion',
                'name': '逆向观点',
                'level': 'medium',
                'description': f'多空比{sentiment_ratio:.1f}，少数人看好'
            })

        if stock_data.get('dividend_yield', 0) > 4 and post_count < 100:
            signals.append({
                'type': 'high_dividend',
                'name': '高股息',
                'level': 'high',
                'description': f'股息率{stock_data.get("dividend_yield")}%，关注度低'
            })

        if stock_data.get('research_count', 0) < 3 and financial_score > 65:
            signals.append({
                'type': 'institutional_neglect',
                'name': '机构低覆盖',
                'level': 'medium',
                'description': '机构研报覆盖少，基本面良好'
            })

        if sentiment_ratio < 0.3 and post_count > 50:
            signals.append({
                'type': 'negative_sentiment',
                'name': '过度悲观',
                'level': 'medium',
                'description': '市场情绪过度悲观，可能存在反弹机会'
            })

        return signals

    def get_undervalued_stocks(self, stocks_data: List[Dict], social_data: Dict) -> List[Dict]:
        undervalued = []

        for stock in stocks_data:
            code = stock.get('code')
            code_social = social_data.get(code, {})

            signals = self.detect(stock, code_social)
            if signals:
                stock['signals'] = signals
                stock['signal_count'] = len(signals)
                undervalued.append(stock)

        undervalued.sort(key=lambda x: x['signal_count'], reverse=True)
        return undervalued


undervalued_detector = UndervaluedDetector()
