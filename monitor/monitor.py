from typing import Dict, List, Optional
from datetime import datetime
import logging
import yaml
import os

logger = logging.getLogger(__name__)


class AlertRule:
    def __init__(self, name: str, condition: str, threshold: float, level: str = 'warning'):
        self.name = name
        self.condition = condition
        self.threshold = threshold
        self.level = level


class Monitor:
    def __init__(self):
        self.alerts: List[Dict] = []
        self.rules = self._load_rules()

    def _load_rules(self) -> List[AlertRule]:
        return [
            AlertRule('price_drop', '>=', 5, 'critical'),
            AlertRule('volume_surge', '>=', 3, 'warning'),
            AlertRule('volume_plunge', '<=', 0.3, 'warning'),
            AlertRule('turnover_rate', '>=', 20, 'info'),
            AlertRule('limit_up', '>=', 9.9, 'info'),
            AlertRule('limit_down', '<=', -9.9, 'critical'),
        ]

    def check_stock(self, stock: Dict) -> List[Dict]:
        alerts = []

        change_pct = abs(stock.get('change_pct', 0))

        if change_pct >= 9.9:
            alerts.append({
                'type': 'limit_move',
                'level': 'info' if change_pct > 0 else 'critical',
                'code': stock.get('code'),
                'message': f"{stock.get('code')} {'涨停' if change_pct > 0 else '跌停'}"
            })

        if change_pct >= 5:
            alerts.append({
                'type': 'price_alert',
                'level': 'warning',
                'code': stock.get('code'),
                'message': f"{stock.get('code')} 涨跌幅超过5%: {change_pct:.2f}%"
            })

        turnover = stock.get('turnover_rate', 0)
        if turnover >= 20:
            alerts.append({
                'type': 'turnover_alert',
                'level': 'info',
                'code': stock.get('code'),
                'message': f"{stock.get('code')} 换手率过高: {turnover:.1f}%"
            })

        volume_ratio = stock.get('volume_ratio', 1)
        if volume_ratio >= 3:
            alerts.append({
                'type': 'volume_surge',
                'level': 'warning',
                'code': stock.get('code'),
                'message': f"{stock.get('code')} 成交量突增: {volume_ratio:.1f}倍"
            })

        return alerts

    def check_portfolio(self, positions: Dict, prices: Dict) -> List[Dict]:
        alerts = []

        for code, pos in positions.items():
            if code not in prices:
                continue

            current_price = prices[code]
            entry_price = pos.get('avg_price', current_price)
            pnl_pct = (current_price - entry_price) / entry_price * 100

            if pnl_pct <= -7:
                alerts.append({
                    'type': 'stop_loss',
                    'level': 'critical',
                    'code': code,
                    'message': f"{code} 触发止损: {pnl_pct:.1f}%"
                })
            elif pnl_pct >= 15:
                alerts.append({
                    'type': 'stop_profit',
                    'level': 'warning',
                    'code': code,
                    'message': f"{code} 触发止盈: {pnl_pct:.1f}%"
                })

            if pnl_pct <= -5:
                alerts.append({
                    'type': 'loss_warning',
                    'level': 'warning',
                    'code': code,
                    'message': f"{code} 浮亏超过5%: {pnl_pct:.1f}%"
                })

        return alerts

    def check_market(self, market_data: Dict) -> List[Dict]:
        alerts = []

        up_count = market_data.get('up_count', 0)
        down_count = market_data.get('down_count', 0)
        total = up_count + down_count

        if total > 0:
            up_ratio = up_count / total

            if up_ratio > 0.9:
                alerts.append({
                    'type': 'market_overheat',
                    'level': 'warning',
                    'message': f"市场过热: 上涨占比{up_ratio*100:.0f}%"
                })
            elif up_ratio < 0.1:
                alerts.append({
                    'type': 'market_fear',
                    'level': 'warning',
                    'message': f"市场恐慌: 上涨占比{up_ratio*100:.0f}%"
                })

        return alerts

    def send_alert(self, alert: Dict):
        logger.warning(f"ALERT [{alert['level']}]: {alert.get('message')}")
        self.alerts.append({
            **alert,
            'timestamp': datetime.now().isoformat()
        })

    def get_alerts(self, level: str = None, limit: int = 50) -> List[Dict]:
        if level:
            return [a for a in self.alerts if a.get('level') == level][-limit:]
        return self.alerts[-limit:]


monitor = Monitor()
