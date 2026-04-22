from typing import List, Dict, Optional
import pandas as pd
from datetime import datetime, date
import logging
import random
from config.settings import settings

logger = logging.getLogger(__name__)

try:
    import tushare as ts
    if settings.TUSHARE_TOKEN:
        ts.set_token(settings.TUSHARE_TOKEN)
        pro = ts.pro_api()
        TUSHARE_AVAILABLE = True
    else:
        TUSHARE_AVAILABLE = False
except ImportError:
    TUSHARE_AVAILABLE = False
    logger.warning("tushare not available")

USE_MOCK_DATA = settings.USE_MOCK_DATA  # Set to False when network works


class FinancialAPI:
    def __init__(self):
        self.use_mock = USE_MOCK_DATA
        import requests
        self.session = requests.Session()
        self.session.trust_env = False

    def get_financial_data(self, code: str) -> Optional[Dict]:
        if TUSHARE_AVAILABLE and not self.use_mock:
            try:
                df = pro.fina_indicator(ts_code=f"{code}.SH" if code.startswith('6') else f"{code}.SZ", limit=4)
                if not df.empty:
                    latest = df.iloc[0]
                    return {
                        'code': code,
                        'report_date': latest['end_date'],
                        'revenue': latest['revenue'],
                        'profit': latest['net_profits'],
                        'total_assets': latest['total_assets'],
                        'total_liabilities': latest['total_liab'],
                        'equity': latest['total_hldr_eqy_excl_min_int'],
                        'roe': latest['roe'],
                        'gross_margin': latest['grossprofit_margin'],
                        'net_margin': latest['netprofit_margin'],
                        'debt_ratio': latest['debt_to_assets'],
                        'profit_growth': latest['netprofit_margin'],
                        'revenue_growth': latest['revenue_year_on_year']
                    }
            except Exception as e:
                logger.warning(f"get_financial_data API error: {e}")

        return self._get_financial_fallback(code)

    def _get_financial_fallback(self, code: str) -> Optional[Dict]:
        if self.use_mock:
            return {
                'code': code,
                'report_date': datetime.now().strftime('%Y-12-31'),
                'revenue': random.uniform(10, 500) * 1e8,
                'profit': random.uniform(1, 50) * 1e8,
                'total_assets': random.uniform(100, 1000) * 1e8,
                'total_liabilities': random.uniform(50, 500) * 1e8,
                'equity': random.uniform(50, 500) * 1e8,
                'roe': random.uniform(5, 25),
                'gross_margin': random.uniform(20, 50),
                'net_margin': random.uniform(5, 20),
                'debt_ratio': random.uniform(30, 70),
                'profit_growth': random.uniform(-10, 30),
                'revenue_growth': random.uniform(-5, 25)
            }
        return None

    def get_valuation(self, code: str) -> Optional[Dict]:
        if TUSHARE_AVAILABLE and not self.use_mock:
            try:
                df = pro.daily_basic(ts_code=f"{code}.SH" if code.startswith('6') else f"{code}.SZ", trade_date=date.today().strftime("%Y%m%d"))
                if not df.empty:
                    latest = df.iloc[0]
                    return {
                        'code': code,
                        'trade_date': latest['trade_date'],
                        'pe': latest['pe'],
                        'pb': latest['pb'],
                        'ps': latest['ps'],
                        'pcf': latest['pcf'],
                        'market_cap': latest['total_mv'],
                        'free_cap': latest['circ_mv']
                    }
            except Exception as e:
                logger.warning(f"get_valuation API error: {e}")

        if self.use_mock:
            return {
                'code': code,
                'trade_date': datetime.now().strftime('%Y-%m-%d'),
                'pe': random.uniform(10, 40),
                'pb': random.uniform(1, 5),
                'ps': random.uniform(1, 10),
                'pcf': random.uniform(5, 20),
                'market_cap': random.uniform(100, 5000) * 1e8,
                'free_cap': random.uniform(50, 2000) * 1e8
            }
        return None

    def get_dividend_yield(self, code: str) -> Optional[float]:
        if TUSHARE_AVAILABLE and not self.use_mock:
            try:
                df = pro.dividend(ts_code=f"{code}.SH" if code.startswith('6') else f"{code}.SZ")
                if not df.empty:
                    latest = df.iloc[0]
                    if latest.get('div'):
                        return float(latest['div'])
            except Exception as e:
                logger.warning(f"get_dividend_yield API error: {e}")

        if self.use_mock:
            return random.uniform(0.5, 4.0)
        return None


financial_api = FinancialAPI()
