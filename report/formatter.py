from typing import Dict, List
from datetime import datetime, date
import logging

logger = logging.getLogger(__name__)


class ReportFormatter:
    def __init__(self):
        self.date = datetime.now().strftime('%Y-%m-%d')

    def generate(self, hot_topics: List[Dict], recommendations: List[Dict], undervalued: List[Dict], 
               market_summary: Dict = None) -> str:
        report = f"""# 每日选股报告 - {self.date}

## 一、市场热点
{self._format_hot_topics(hot_topics)}

## 二、推荐股票池
{self._format_recommendations(recommendations)}

## 三、低估机会
{self._format_undervalued(undervalued)}

## 四、市场概况
{self._format_market(market_summary)}

---
*报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*
"""
        return report

    def _format_hot_topics(self, topics: List[Dict]) -> str:
        if not topics:
            return "暂无热点数据"

        lines = []
        for i, topic in enumerate(topics[:10], 1):
            code = topic.get('code', 'N/A')
            name = topic.get('name', '')
            score = topic.get('hot_score', 0)
            lines.append(f"{i}. **{code}** {name} (热度: {score:.1f})")

        return '\n'.join(lines)

    def _format_recommendations(self, recs: List[Dict]) -> str:
        if not recs:
            return "暂无推荐"

        lines = []
        for rec in recs[:20]:
            code = rec.get('code', '')
            name = rec.get('name', code)
            score = rec.get('final_score', 0)
            rec_type = rec.get('recommendation', 'watch')

            tech = rec.get('tech_score', 0)
            fund = rec.get('fund_score', 0)
            social = rec.get('social_score', 0)

            lines.append(f"- **{code}** {name} | 得分:{score:.1f} | 类型:{rec_type} | 技术:{tech:.0f} 基本面:{fund:.0f} 舆情:{social:.0f}")

        return '\n'.join(lines) if lines else "暂无推荐"

    def _format_undervalued(self, stocks: List[Dict]) -> str:
        if not stocks:
            return "暂无低估机会"

        lines = []
        for s in stocks[:10]:
            code = s.get('code', '')
            signals = s.get('signals', [])
            signal_names = ', '.join([sig.get('name', '') for sig in signals[:2]])
            lines.append(f"- **{code}**: {signal_names}")

        return '\n'.join(lines) if lines else "暂无低估机会"

    def _format_market(self, market: Dict) -> str:
        if not market:
            return "暂无市场数据"

        up = market.get('up_count', 0)
        down = market.get('down_count', 0)
        total = up + down

        lines = []
        lines.append(f"上涨: {up} | 下跌: {down} | 总计: {total}")
        lines.append(f"成交额: {market.get('total_amount', 0):.0f}亿")

        return '\n'.join(lines)

    def format_stock_detail(self, stock: Dict) -> str:
        code = stock.get('code', '')
        name = stock.get('name', code)
        price = stock.get('price', 0)
        change = stock.get('change_pct', 0)

        lines = [
            f"## {code} {name}",
            f"现价: {price:.2f} ({change:+.2f}%)",
            f"",
            f"综合得分: {stock.get('final_score', 0):.1f}",
            f"- 技术分: {stock.get('tech_score', 0):.1f}",
            f"- 基本面分: {stock.get('fund_score', 0):.1f}",
            f"- 舆情分: {stock.get('social_score', 0):.1f}",
            f"",
            f"推荐: {stock.get('recommendation', 'hold')}",
        ]

        return '\n'.join(lines)


report_formatter = ReportFormatter()
