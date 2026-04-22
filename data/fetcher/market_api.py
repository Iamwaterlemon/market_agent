from typing import List, Dict, Optional
import pandas as pd
from datetime import datetime, date, timedelta
import logging
import random
import subprocess
import json
from urllib.parse import quote
from config.settings import settings

logger = logging.getLogger(__name__)

try:
    import akshare as ak
    AKSHARE_AVAILABLE = True
except ImportError:
    AKSHARE_AVAILABLE = False

USE_MOCK_DATA = settings.USE_MOCK_DATA  # Set to False when network works

# 东方财富API服务器IP
EASTMONEY_HOST = "push2.eastmoney.com"
EASTMONEY_IP = "14.103.191.91"

MOCK_STOCKS = {
    '000001': {'name': '平安银行', 'base_price': 12.5},
    '600000': {'name': '浦发银行', 'base_price': 8.2},
    '600519': {'name': '贵州茅台', 'base_price': 1680.0},
    '000858': {'name': '五粮液', 'base_price': 145.0},
    '300750': {'name': '宁德时代', 'base_price': 185.0},
    '601318': {'name': '中国平安', 'base_price': 48.5},
    '600036': {'name': '招商银行', 'base_price': 32.8},
    '000333': {'name': '美的集团', 'base_price': 58.0},
}


class MarketAPI:
    def __init__(self):
        self.use_mock = USE_MOCK_DATA

    def _curl_request(self, url: str) -> Optional[dict]:
        # Try shell=True first (needed for --resolve), fallback to list
        cmd_str = f'curl -s --connect-timeout 30 --resolve "{EASTMONEY_HOST}:443:{EASTMONEY_IP}" -H "Host: {EASTMONEY_HOST}" "{url}"'
        
        # Try with shell=False by building proper args
        try:
            # Build the URL as a single arg
            curl_cmd = [
                'curl', '-s', '--connect-timeout', '30',
                '--resolve', f'{EASTMONEY_HOST}:443:{EASTMONEY_IP}',
                '-H', f'Host: {EASTMONEY_HOST}',
                '--http1.1',  # Force HTTP/1.1
                url
            ]
            result = subprocess.run(curl_cmd, capture_output=True, timeout=35)
            if result.returncode == 0 and result.stdout:
                return json.loads(result.stdout)
        except Exception as e:
            pass
        
        # Fallback to shell=True
        try:
            result = subprocess.run(cmd_str, shell=True, capture_output=True, timeout=35)
            if result.returncode == 0 and result.stdout:
                return json.loads(result.stdout)
            else:
                logger.warning(f"Curl failed: returncode={result.returncode}, stderr={result.stderr.decode()[:200] if result.stderr else 'None'}")
        except Exception as e:
            logger.warning(f"Curl error: {e}")
        return None

    def _get_stock_list(self) -> List[Dict]:
        fs = "m:0+t:6,m:0+t:80,m:1+t:2,m:1+t:23,m:0+t:81+s:2048"
        url = f"https://{EASTMONEY_HOST}/api/qt/clist/get?pn=1&pz=5000&po=1&np=1&ut=bd1d9ddb04089700cf9c27f6f7426281&fltt=2&invt=2&wbp2a=%7Cwbp2a&fid=f3&fs={quote(fs)}&fields=f2,f3,f4,f5,f6,f7,f8,f9,f10,f12,f13,f14,f15,f16,f17,f18,f20,f21,f23,f24,f25,f22,f11,f62"

        try:
            data = self._curl_request(url)
            if data and data.get('data') and data['data'].get('diff'):
                diff = data['data']['diff']
                if isinstance(diff, dict):
                    return list(diff.values())
                return diff
        except Exception as e:
            logger.warning(f"API request failed: {e}")
        return []

    def get_realtime_quote(self, code: str) -> Optional[Dict]:
        try:
            stocks = self._get_stock_list()
            for s in stocks:
                if s.get('f12') == code:
                    return {
                        'code': code,
                        'name': s.get('f14', ''),
                        'price': s.get('f2'),
                        'change_pct': s.get('f3'),
                        'volume': s.get('f5'),
                        'amount': s.get('f6'),
                        'bid1_price': s.get('f7'),
                        'ask1_price': s.get('f8'),
                        'update_time': datetime.now()
                    }
        except Exception as e:
            logger.warning(f"get_realtime_quote error: {e}")

        if self.use_mock:
            return self._mock_quote(code)
        return None

    def get_realtime_all(self) -> List[Dict]:
        try:
            return self._get_stock_list()
        except Exception as e:
            logger.warning(f"get_realtime_all error: {e}")

        if self.use_mock:
            return self._mock_all_stocks()
        return []

    def get_kline(self, code: str, days: int = 60, adjust: str = "qfq") -> pd.DataFrame:
        secid = f'1.{code}' if code.startswith('6') else f'0.{code}'
        
        # Use shell=True for the kline API
        url = f"https://push2his.eastmoney.com/api?ut=bd1d9ddb04089700cf9c27f6f7426281&fields1=f1,f2,f3,f4,f5,f6&fields2=f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61&klt=101&fqt=1&beg={(date.today() - timedelta(days=days*2)).strftime('%Y%m%d')}&end={date.today().strftime('%Y%m%d')}&lmt={days}&secid={secid}"
        
        cmd = f'curl -s --connect-timeout 30 --resolve "push2his.eastmoney.com:443:{EASTMONEY_IP}" -H "Host: push2his.eastmoney.com" "{url}"'
        
        try:
            result = subprocess.run(cmd, shell=True, capture_output=True, timeout=35)
            if result.returncode == 0 and result.stdout:
                data = json.loads(result.stdout)
                if data and data.get('data') and data['data'].get('klines'):
                    klines = data['data']['klines']
                    records = []
                    for k in klines:
                        parts = k.split(',')
                        if len(parts) >= 6:
                            records.append({
                                'trade_date': datetime.strptime(parts[0], '%Y-%m-%d').date(),
                                'code': code,
                                'open': float(parts[1]),
                                'close': float(parts[2]),
                                'high': float(parts[3]),
                                'low': float(parts[4]),
                                'volume': int(float(parts[5])),
                                'amount': float(parts[6]) if len(parts) > 6 else 0,
                                'amplitude': float(parts[7]) if len(parts) > 7 else 0,
                                'change_pct': float(parts[8]) if len(parts) > 8 else 0,
                                'turnover_rate': float(parts[9]) if len(parts) > 9 else 0,
                            })
                    df = pd.DataFrame(records)
                    return df.sort_values('trade_date') if not df.empty else df
        except Exception as e:
            logger.warning(f"get_kline error for {code}: {e}")

        if self.use_mock:
            return self._mock_kline(code, days)
        return pd.DataFrame()

    def get_stock_info(self, code: str) -> Optional[Dict]:
        if self.use_mock:
            return self._mock_stock_info(code)
        return None

    def get_hot_stocks(self) -> List[Dict]:
        try:
            fs = "m:1+t:23,m:0+t:81"
            url = f"https://{EASTMONEY_HOST}/api/qt/clist/get?pn=1&pz=50&po=1&np=1&ut=bd1d9ddb04089700cf9c27f6f7426281&fltt=2&fs={quote(fs)}"
            data = self._curl_request(url)
            if data and data.get('data') and data['data'].get('diff'):
                stocks = data['data']['diff']
                if isinstance(stocks, dict):
                    stocks = list(stocks.values())
                return [{
                    '代码': s.get('f12'),
                    '股票名称': s.get('f14'),
                    '最新价': s.get('f2'),
                    '涨跌幅': s.get('f3'),
                    '热度': int(s.get('f3', 0) * 1000) if s.get('f3') else 0
                } for s in stocks]
        except Exception as e:
            logger.warning(f"get_hot_stocks error: {e}")

        if self.use_mock:
            return self._mock_hot_stocks()
        return []

    def get_market_turnover(self) -> Optional[Dict]:
        try:
            stocks = self._get_stock_list()
            if stocks:
                total_vol = sum(s.get('f5', 0) for s in stocks)
                total_amt = sum(s.get('f6', 0) for s in stocks)
                up_count = sum(1 for s in stocks if s.get('f3', 0) > 0)
                down_count = sum(1 for s in stocks if s.get('f3', 0) < 0)
                return {
                    'total_volume': int(total_vol),
                    'total_amount': float(total_amt),
                    'up_count': up_count,
                    'down_count': down_count,
                    'update_time': datetime.now()
                }
        except Exception as e:
            logger.warning(f"get_market_turnover error: {e}")

        if self.use_mock:
            return {
                'total_volume': 50000000000,
                'total_amount': 800000000000,
                'up_count': 2000,
                'down_count': 1500,
                'update_time': datetime.now()
            }
        return None

    def _mock_quote(self, code: str) -> Dict:
        stock = MOCK_STOCKS.get(code, {'name': f'股票{code}', 'base_price': 10.0})
        price = stock['base_price'] * random.uniform(0.95, 1.05)
        return {
            'code': code,
            'name': stock['name'],
            'price': price,
            'change_pct': random.uniform(-5, 5),
            'volume': random.randint(1000000, 50000000),
            'amount': price * random.randint(1000000, 50000000),
            'bid1_price': price * 0.998,
            'ask1_price': price * 1.002,
            'update_time': datetime.now()
        }

    def _mock_all_stocks(self) -> List[Dict]:
        return [
            {
                'f12': code,
                'f14': info['name'],
                'f2': info['base_price'] * random.uniform(0.95, 1.05),
                'f3': random.uniform(-5, 5),
                'f5': random.randint(1000000, 50000000),
                'f6': random.randint(10000000, 500000000),
            }
            for code, info in MOCK_STOCKS.items()
        ]

    def _mock_kline(self, code: str, days: int) -> pd.DataFrame:
        stock = MOCK_STOCKS.get(code, {'name': f'股票{code}', 'base_price': 10.0})
        base = stock['base_price']

        dates = pd.date_range(end=datetime.now(), periods=days, freq='D')
        dates = [d for d in dates if d.weekday() < 5]

        data = []
        price = base
        for d in dates:
            change = random.uniform(-0.03, 0.03)
            price = price * (1 + change)
            volume = random.randint(1000000, 50000000)
            data.append({
                'trade_date': d.date(),
                'code': code,
                'open': price * random.uniform(0.98, 1.02),
                'high': price * random.uniform(1.00, 1.05),
                'low': price * random.uniform(0.95, 1.00),
                'close': price,
                'volume': volume,
                'amount': volume * price,
                'change_pct': change * 100,
            })

        return pd.DataFrame(data)

    def _mock_stock_info(self, code: str) -> Dict:
        stock = MOCK_STOCKS.get(code, {'name': f'股票{code}', 'base_price': 10.0})
        return {
            'code': code,
            'name': stock['name'],
            'industry': '未知',
            'sector': '未知',
            'market': 'A股',
            'list_date': '2010-01-01',
            'total_shares': 1000000000,
            'free_shares': 800000000,
        }

    def _mock_hot_stocks(self) -> List[Dict]:
        return [
            {
                '代码': code,
                '股票名称': info['name'],
                '最新价': info['base_price'],
                '涨跌幅': random.uniform(-3, 5),
                '热度': random.randint(1000, 10000)
            }
            for code, info in MOCK_STOCKS.items()
        ]


market_api = MarketAPI()
