from typing import Dict, List, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class SignalGenerator:
    def __init__(self):
        self.buy_conditions = [
            ('综合得分 >= 70', lambda x: x.get('final_score', 0) >= 70),
            ('技术分>=60 且 基本面>=50', lambda x: x.get('tech_score', 0) >= 60 and x.get('fund_score', 0) >= 50),
            ('技术金叉+趋势向上', lambda x: x.get('tech_signal') == 'golden' and x.get('trend') == 'up'),
            ('低估信号+舆情转暖', lambda x: x.get('undervalued_signals') and x.get('sentiment') == 'bullish'),
        ]

    def generate_signal(self, stock_data: Dict) -> Dict:
        score = stock_data.get('final_score', 0)

        if score >= 70:
            signal = 'buy'
        elif score >= 55:
            signal = 'watch'
        elif score < 30:
            signal = 'sell'
        else:
            signal = 'hold'

        reasons = []
        if score >= 70:
            reasons.append(f"综合得分{score:.1f}超过70分")
        if stock_data.get('tech_score', 0) >= 60:
            reasons.append("技术面强势")
        if stock_data.get('fund_score', 0) >= 60:
            reasons.append("基本面良好")
        if stock_data.get('social_score', 0) >= 60:
            reasons.append("舆情热度高")

        return {
            'code': stock_data.get('code'),
            'signal': signal,
            'score': score,
            'reasons': reasons,
            'timestamp': datetime.now().isoformat()
        }

    def batch_generate(self, stocks: List[Dict]) -> List[Dict]:
        signals = []
        for stock in stocks:
            sig = self.generate_signal(stock)
            if sig['signal'] != 'hold':
                signals.append(sig)
        return signals


signal_generator = SignalGenerator()
