from typing import Dict, List, Optional
import logging
import yaml
import os

logger = logging.getLogger(__name__)


class RiskManager:
    def __init__(self, config_path: str = None):
        if config_path is None:
            # proj_root = os.environ.get('MARKET_AGENT_ROOT', '/mnt/e/project/open_project/market_agent')
            # config_path = os.path.join(proj_root, 'config', 'strategies.yaml')
            BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            config_path = os.path.join(BASE_DIR, "config", "strategies.yaml")
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)

    def check_risk(self, stock: Dict, portfolio: Dict = None) -> Dict:
        warnings = []
        passed = True

        if stock.get('daily_change', 0) < -7:
            warnings.append("跌幅接近跌停")
            passed = False

        if not stock.get('volume') or stock.get('volume', 0) < 1_000_000:
            warnings.append("流动性不足(日成交<1000万)")
            passed = False

        if stock.get('pe') and stock.get('pe') > 100:
            warnings.append("PE过高(>100)")
            passed = False

        if stock.get('pe') and stock.get('pe') < 0:
            warnings.append("亏损股票")
            passed = False

        blacklist = ['st', '*st', 'st', '退']
        name = stock.get('name', '')
        if any(b in name.lower() for b in blacklist):
            warnings.append("ST/退市股票")
            passed = False

        if portfolio:
            position = portfolio.get(stock.get('code'), 0)
            if position > 20:
                warnings.append("单股仓位超20%")
                passed = False

        return {
            'passed': passed,
            'warnings': warnings,
            'risk_level': 'low' if passed else ('medium' if len(warnings) < 2 else 'high')
        }

    def calculate_position(self, stock: Dict, total_capital: float, risk_level: str = 'medium') -> float:
        if risk_level == 'low':
            max_position = 0.20
        elif risk_level == 'medium':
            max_position = 0.15
        else:
            max_position = 0.10

        volatility = stock.get('volatility', 0.02)
        if volatility > 0.05:
            max_position *= 0.5
        elif volatility > 0.03:
            max_position *= 0.7

        return min(total_capital * max_position, total_capital * 0.20)

    def check_stop_loss(self, entry_price: float, current_price: float, position_type: str = 'long') -> bool:
        if position_type != 'long':
            return False

        loss_pct = (current_price - entry_price) / entry_price

        if loss_pct <= -0.07:
            return True

        return False

    def check_stop_profit(self, entry_price: float, current_price: float, 
                    holding_days: int, position_type: str = 'long') -> bool:
        if position_type != 'long':
            return False

        profit_pct = (current_price - entry_price) / entry_price

        if holding_days > 60 and profit_pct > 0.15:
            return True

        if profit_pct > 0.30:
            return True

        return False


risk_manager = RiskManager()
