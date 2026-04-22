from typing import Dict, List
import logging

logger = logging.getLogger(__name__)


class DragonTigerStrategy:
    def __init__(self, name: str = "dragon_tiger"):
        self.name = name

    def get_dragon_tiger(self, date: str = None) -> List[Dict]:
        try:
            import akshare as ak
            if date:
                df = ak.stock_zh_a_tick的资金流向历史(date=date.replace('-', ''))
            else:
                df = ak.stock_zh_a_tick的资金流向()
            return df.to_dict('records') if not df.empty else []
        except Exception as e:
            logger.error(f"get_dragon_tiger error: {e}")
            return []

    def analyze(self, records: List[Dict]) -> List[Dict]:
        if not records:
            return []

        scored = []
        for r in records:
            score = 0
            code = r.get('代码', '')
            name = r.get('名称', '')
            main_net = r.get('主力净流入-净额', 0) or 0
            main_ratio = r.get('主力净流入-净占比', 0) or 0

            if main_net > 1e8:
                score += 40
            elif main_net > 5000:
                score += 25

            if main_ratio > 20:
                score += 30
            elif main_ratio > 10:
                score += 20

            close = r.get('收盘', 0) or 0
            change = r.get('涨跌幅', 0) or 0

            if change > 0 and main_net > 0:
                score += 20

            if score >= 50:
                scored.append({
                    'code': code,
                    'name': name,
                    'score': score,
                    'main_net': main_net,
                    'main_ratio': main_ratio,
                    'change': change
                })

        scored.sort(key=lambda x: x['score'], reverse=True)
        return scored[:10]


dragon_tiger_strategy = DragonTigerStrategy()
