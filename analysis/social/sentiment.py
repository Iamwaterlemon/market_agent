from typing import Dict, List
import re
import logging

logger = logging.getLogger(__name__)


class SentimentAnalyzer:
    BULLISH_KEYWORDS = [
        '看好', '买入', '加仓', '暴涨', '牛', '起飞', '涨停', '抄底', '增持',
        '低吸', '满仓', '梭哈', '赚', '利好', '爆发', '突破', '反弹', '反转',
        '重仓', '干', '怼', '爽', '大肉', '暴富', '起飞', '翻倍', '地天板'
    ]
    BEARISH_KEYWORDS = [
        '看空', '卖出', '清仓', '暴跌', '跌停', '跑路', '割肉', '减持',
        '亏', '利空', '破位', '大跌', '崩盘', '跑', '割', '清', '跌',
        '套', '坑', '翔', '垃圾', '骗', '减持', '出货', '砸盘', '天地面'
    ]

    def analyze(self, text: str) -> float:
        if not text:
            return 0.0

        text_lower = text.lower()
        bullish_count = sum(1 for kw in self.BULLISH_KEYWORDS if kw in text)
        bearish_count = sum(1 for kw in self.BEARISH_KEYWORDS if kw in text)

        total = bullish_count + bearish_count
        if total == 0:
            return 0.0

        return (bullish_count - bearish_count) / total

    def analyze_batch(self, texts: List[str]) -> List[float]:
        return [self.analyze(t) for t in texts]

    def aggregate(self, posts: List[Dict]) -> Dict:
        sentiments = [self.analyze(p.get('content', '')) for p in posts]
        bullish_posts = [s for s in sentiments if s > 0.1]
        bearish_posts = [s for s in sentiments if s < -0.1]

        bullish_count = len(bullish_posts)
        bearish_count = len(bearish_posts)

        avg_sentiment = sum(sentiments) / len(sentiments) if sentiments else 0.0

        ratio = bullish_count / (bearish_count + 1)

        return {
            'bullish_count': bullish_count,
            'bearish_count': bearish_count,
            'bullish_ratio': ratio,
            'avg_sentiment': round(avg_sentiment, 4),
            'total_posts': len(posts),
            'signal': 'bullish' if bullish_count > bearish_count * 2 else 'bearish' if bearish_count > bullish_count * 2 else 'neutral'
        }


sentiment_analyzer = SentimentAnalyzer()
