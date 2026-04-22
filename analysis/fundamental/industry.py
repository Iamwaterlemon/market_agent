from typing import Dict, List, Optional
import logging

logger = logging.getLogger(__name__)


class IndustryAnalyzer:
    SECTOR_MAPPING = {
        '新能源': ['光伏', '风电', '锂电池', '储能', '电力'],
        '科技': ['芯片', '半导体', '软件', '计算机', '电子'],
        '医药': ['中药', '生物制品', '医疗器械', '医疗服务', '化学制药'],
        '消费': ['食品饮料', '家电', '纺织服装', '零售', '旅游'],
        '金融': ['银行', '保险', '证券', '多元金融'],
        '制造': ['工程机械', '汽车', '军工', '化工', '钢铁'],
        '基建': ['房地产', '建筑', '建材', '装饰园林'],
        '公用': ['电力', '燃气', '水务', '环保'],
        '传媒': ['游戏', '影视', '广告', '数字媒体'],
        '农业': ['种植业', '养殖业', '农化', '林业'],
    }

    SECTOR_ROTATION = {
        'up': ['新能源', '科技', '制造'],
        'down': ['金融', '基建', '公用'],
    }

    def get_industry(self, industry_name: str) -> str:
        for sector, keywords in self.SECTOR_MAPPING.items():
            for kw in keywords:
                if kw in industry_name:
                    return sector
        return '其他'

    def analyze_sector(self, industry_name: str) -> Dict:
        sector = self.get_industry(industry_name)

        return {
            'industry': industry_name,
            'sector': sector,
            'cyclical': sector in ['金融', '基建', '制造', '科技'],
            'defensive': sector in ['医药', '消费', '公用', '农业']
        }

    def get_sector_rotation(self, market_trend: str) -> List[str]:
        return self.SECTOR_ROTATION.get(market_trend, [])

    def calculate_heatmap(self, stocks_data: List[Dict]) -> Dict[str, float]:
        sector_performance = {}

        for stock in stocks_data:
            sector = self.get_industry(stock.get('industry', ''))
            if sector not in sector_performance:
                sector_performance[sector] = []
            sector_performance[sector].append(stock.get('change_pct', 0))

        heatmap = {}
        for sector, changes in sector_performance.items():
            heatmap[sector] = sum(changes) / len(changes) if changes else 0

        return dict(sorted(heatmap.items(), key=lambda x: x[1], reverse=True))


industry_analyzer = IndustryAnalyzer()
