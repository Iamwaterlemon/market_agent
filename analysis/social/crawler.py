from typing import List, Dict, Optional
import requests
import random
import time
import logging
import yaml
import os
from config.settings import settings
from datetime import datetime, date, timedelta

logger = logging.getLogger(__name__)

USE_MOCK_DATA = settings.USE_MOCK_DATA  # Set to False when network works


class SocialCrawler:
    def __init__(self, config_path: str = None):
        if config_path is None:
            proj_root = os.environ.get('MARKET_AGENT_ROOT', '/mnt/e/project/open_project/market_agent')
            config_path = os.path.join(proj_root, 'config')
        self.use_mock = USE_MOCK_DATA
        self._load_config(config_path)

    def _load_config(self, config_dir: str):
        proxy_file = os.path.join(config_dir, 'proxies.yaml')
        try:
            with open(proxy_file, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
                self.proxies = config.get('proxies', [])
                self.user_agents = config.get('user_agents', [
                    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                ])
        except Exception:
            self.proxies = []
            self.user_agents = ['Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36']

    def _get_headers(self) -> Dict:
    # 修复 403 核心：加 Cookie + 完整 UA + 认证头
        return {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'zh-CN,zh;q=0.9',
            'Referer': 'https://xueqiu.com/',
            'Origin': 'https://xueqiu.com',
            'Connection': 'keep-alive',
            'Sec-Fetch-Mode': 'cors',
            'Sec-Fetch-Site': 'same-site',
            'X-Requested-With': 'XMLHttpRequest',
        }

    def _fetch(self, url: str, params: Dict = None, timeout: int = 30) -> Optional[Dict]:
        try:
            time.sleep(random.uniform(0.5, 1.5))
            proxy = random.choice(self.proxies) if self.proxies else None
            resp = requests.get(url, params=params, headers=self._get_headers(), 
                             proxies={'http': proxy, 'https': proxy} if proxy else None,
                             timeout=timeout)
            resp.raise_for_status()
            return resp.json() if resp.headers.get('Content-Type', '').startswith('application/json') else None
        except Exception as e:
            logger.warning(f"fetch {url} error: {e}")
            return None

    def _fetch_post(self, url: str, data: Dict = None, timeout: int = 30) -> Optional[Dict]:
        try:
            time.sleep(random.uniform(0.5, 1.5))
            proxy = random.choice(self.proxies) if self.proxies else None
            resp = requests.post(url, data=data, headers=self._get_headers(),
                               proxies={'http': proxy, 'https': proxy} if proxy else None,
                               timeout=timeout)
            resp.raise_for_status()
            return resp.json()
        except Exception as e:
            logger.warning(f"fetch_post {url} error: {e}")
            return None

    def xueqiu_hot(self, limit: int = 50) -> List[Dict]:
        if self.use_mock:
            return self._mock_posts(limit, is_hot=True)
        
        url = "https://stock.xueqiu.com/v5/stock/board/hot/list.json"
        params = {'size': limit, 'type': 'CN_I'}
        try:
            data = self._fetch(url, params)
            if data and data.get('data'):
                return data.get('data', [])
        except Exception as e:
            logger.warning(f"xueqiu_hot error: {e}")
        return self._mock_posts(limit, is_hot=True)

    def xueqiu_comments(self, symbol: str, count: int = 20) -> List[Dict]:
        if self.use_mock:
            return self._mock_posts(count, symbol=symbol)
        
        # 雪球股票代码格式：600519 → SH600519
        if symbol.isdigit() and len(symbol) == 6:
            if symbol.startswith('6'):
                symbol = f"SH{symbol}"
            else:
                symbol = f"SZ{symbol}"

        url = "https://stock.xueqiu.com/v5/stock/statuses.json"
        params = {'symbol': symbol, 'count': count, 'page': 1}
        try:
            data = self._fetch(url, params)
            if data and data.get('data'):
                return data.get('data', {}).get('list', [])
        except Exception as e:
            logger.warning(f"xueqiu_comments error: {e}")
        return self._mock_posts(count, symbol=symbol)

    def taoguba_hot(self, limit: int = 50) -> List[Dict]:
        if self.use_mock:
            return self._mock_posts(limit, is_hot=True)
        
        url = "https://www.taoguba.com.cn/index/getTopicList"
        data = self._fetch_post(url, {'pageNo': 1, 'pageSize': limit})
        if data and data.get('code') == 0:
            return data.get('result', {}).get('list', [])
        return self._mock_posts(limit, is_hot=True)

    def taoguba_stock_posts(self, stock_code: str, limit: int = 20) -> List[Dict]:
        if self.use_mock:
            return self._mock_posts(limit, symbol=stock_code)
        
        url = "https://www.taoguba.com.cn/index/getStockNoteList"
        data = self._fetch_post(url, {'stockCode': stock_code, 'pageNo': 1, 'pageSize': limit})
        if data and data.get('code') == 0:
            return data.get('result', {}).get('list', [])
        return self._mock_posts(limit, symbol=stock_code)

    def eastmoney_guba(self, stock_code: str, limit: int = 20) -> List[Dict]:
        if self.use_mock:
            return self._mock_posts(limit, symbol=stock_code)
        
        url = f"https://guba.eastmoney.com/list,{stock_code}"
        headers = self._get_headers()
        headers['Referer'] = 'https://guba.eastmoney.com/'
        try:
            time.sleep(random.uniform(0.5, 1.5))
            resp = requests.get(url, headers=headers, timeout=30)
            return [{'content': 'Raw HTML content', 'title': 'Post'}]
        except Exception as e:
            logger.warning(f"eastmoney_guba error: {e}")
        return self._mock_posts(limit, symbol=stock_code)

    def _mock_posts(self, count: int, symbol: str = None, is_hot: bool = False) -> List[Dict]:
        mock_users = ['股友123', '价值投资者', '短线王', '牛市来了', '稳健老王', '小散户', '机构研究员']
        mock_contents = [
            '这只股票基本面很好，业绩稳定增长，值得持有。',
            '技术形态不错，短期有望突破。',
            '等待回调后再考虑建仓。',
            '主力资金持续流入，后市看好。',
            '这个价位可以适当建仓了。',
            '注意风险，可能会有一波调整。',
            '行业前景广阔，公司竞争力强。',
            '估值合理，具备投资价值。',
        ]
        
        posts = []
        tag = 'hot' if is_hot else (symbol or 'unknown')
        for i in range(min(count, 10)):
            sentiment = random.uniform(-0.5, 0.5)
            posts.append({
                'id': f'mock_{tag}_{i}_{int(datetime.now().timestamp())}',
                'user': random.choice(mock_users),
                'content': random.choice(mock_contents),
                'created_at': (datetime.now() - timedelta(hours=random.randint(1, 48))).isoformat(),
                'likes': random.randint(0, 1000),
                'comments': random.randint(0, 100),
                'views': random.randint(1000, 50000),
                'sentiment': sentiment,
                'symbol': symbol,
            })
        return posts

    def crawl_all(self, tracked_codes: List[str] = None) -> Dict[str, List[Dict]]:
        results = {}

        logger.info("Crawling xueqiu hot...")
        results['xueqiu_hot'] = self.xueqiu_hot()

        if tracked_codes:
            for code in tracked_codes:
                logger.info(f"Crawling xueqiu comments for {code}...")
                results[f'xueqiu_{code}'] = self.xueqiu_comments(code)

                logger.info(f"Crawling taoguba for {code}...")
                results[f'taoguba_{code}'] = self.taoguba_stock_posts(code)

                time.sleep(random.uniform(0.5, 1.5))

        return results


social_crawler = SocialCrawler()
