from typing import List, Dict, Optional
from datetime import datetime, date
import logging
import yaml
import os
import pandas as pd

logger = logging.getLogger(__name__)


class StockSelector:
    def __init__(self, config_path: str = None):
        if config_path is None:
            import os
            proj_root = os.environ.get('MARKET_AGENT_ROOT', '/mnt/e/project/open_project/market_agent')
            config_path = os.path.join(proj_root, 'config', 'strategies.yaml')
        with open(config_path, 'r', encoding='utf-8') as f:
            self.config = yaml.safe_load(f)

        weights = self.config.get('weights', {})
        self.weights = {
            'technical': weights.get('technical', 0.15),
            'fundamental': weights.get('fundamental', 0.30),
            'social': weights.get('social', 0.30),
            'supply_demand': weights.get('supply_demand', 0.25)
        }

        scoring = self.config.get('scoring', {})
        self.buy_threshold = scoring.get('buy_threshold', 70)
        self.watch_threshold = scoring.get('watch_threshold', 55)

    def select(self, universe: List[str], date: str = None) -> List[Dict]:
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')

        results = []

        for code in universe:
            try:
                tech_score = self._technical_score(code) or 50
                fund_score = self._fundamental_score(code) or 50
                social_score = self._social_score(code, date) or 50
                supply_demand_score = self._supply_demand_score(code) or 50

                final_score = (
                    tech_score * self.weights['technical'] +
                    fund_score * self.weights['fundamental'] +
                    social_score * self.weights['social'] +
                    supply_demand_score * self.weights['supply_demand']
                )

                results.append({
                    'code': code,
                    'final_score': round(final_score, 2),
                    'tech_score': round(tech_score, 2),
                    'fund_score': round(fund_score, 2),
                    'social_score': round(social_score, 2),
                    'supply_demand_score': round(supply_demand_score, 2),
                    'selection_date': date
                })
            except Exception as e:
                import traceback
                logger.error(f"select error for {code}: {e}")
                logger.error(traceback.format_exc())

        results.sort(key=lambda x: x['final_score'], reverse=True)
        return results

    def _technical_score(self, code: str) -> float:
        from data.fetcher.market_api import market_api
        from analysis.technical.indicator import tech_indicator
        from analysis.technical.trend import trend_analyzer

        try:
            df = market_api.get_kline(code, days=60)
            if df is None or df.empty:
                return 50

            df = tech_indicator.calculate(df)
            if df is None or df.empty:
                return 50

            indicators = tech_indicator.get_latest(df)
            if indicators is None:
                indicators = {}

            trend = trend_analyzer.analyze(df)
            if trend is None:
                trend = {}

            score = 0

            trend_signal = trend.get('signal')
            if trend_signal == 'buy':
                score += 30
            elif trend_signal == 'watch':
                score += 15

            trend_val = trend.get('trend', '')
            if trend_val and 'up' in str(trend_val):
                score += 20

            macd_cross = indicators.get('macd_cross')
            if macd_cross == 'golden':
                score += 15

            kdj_status = indicators.get('kdj_status')
            if kdj_status == 'oversold':
                score += 10
            elif kdj_status == 'golden':
                score += 10

            if len(df) > 0 and 'volume_ma20' in df.columns:
                vol_ma20 = df['volume_ma20'].iloc[-1]
                vol = df['volume'].iloc[-1]
                if vol_ma20 is not None and vol is not None:
                    try:
                        if not pd.isna(vol_ma20) and not pd.isna(vol) and vol > vol_ma20 * 1.5:
                            score += 10
                    except:
                        pass

            return min(score, 100)
        except Exception as e:
            logger.error(f"tech_score error for {code}: {e}")
            return 50

    def _fundamental_score(self, code: str) -> float:
        from data.fetcher.financial_api import financial_api
        from analysis.fundamental.valuation import valuation_analyzer
        from analysis.fundamental.financial import financial_analyzer

        financial_data = financial_api.get_financial_data(code)
        valuation_data = financial_api.get_valuation(code)

        if not financial_data:
            return 50

        if valuation_data:
            financial_data.update(valuation_data)

        val_score = valuation_analyzer.analyze(financial_data)
        fin_score = financial_analyzer.analyze(financial_data)

        return (val_score.get('score', 50) + fin_score.get('score', 50)) / 2

    def _social_score(self, code: str, date: str) -> float:
        from data.storage.db import db
        from analysis.social.hot_topic import hot_topic_detector
        from analysis.social.sentiment import sentiment_analyzer
        from analysis.social.undervalued import undervalued_detector

        posts = db.fetch_all(
            "SELECT * FROM social_posts WHERE code = ? AND created_at >= ?",
            (code, date)
        )

        if not posts:
            return 50

        sentiment = sentiment_analyzer.aggregate(posts)
        hot = hot_topic_detector.calculate_hot_score(posts)

        score = 0

        hot_score = hot.get(code, 0)
        score += min(hot_score / 10 * 30, 30)

        sentiment_val = sentiment.get('avg_sentiment', 0)
        score += (sentiment_val + 1) / 2 * 30

        undervalued = undervalued_detector.detect(
            {'financial_score': score},
            {'post_count': len(posts), 'bullish_ratio': sentiment.get('bullish_ratio', 1)}
        )
        score += len(undervalued) * 7

        return min(score, 100)

    def _supply_demand_score(self, code: str) -> float:
        from data.fetcher.market_api import market_api
        from analysis.supply_demand.analyzer import supply_demand_analyzer

        stock_info = market_api.get_stock_info(code)
        if not stock_info:
            return 50

        kline = market_api.get_kline(code, days=5)
        stock_data = {
            'code': code,
            'free_shares': stock_info.get('free_shares'),
            'shareholders': stock_info.get('shareholders'),
            'turnover_rate': stock_info.get('turnover_rate'),
        }

        if not kline.empty:
            latest = kline.iloc[-1]
            stock_data['daily_volume'] = latest.get('volume', 0)
            stock_data['change_pct'] = latest.get('change_pct', 0)

        result = supply_demand_analyzer.analyze(stock_data)
        return result.get('score', 50)

    def get_recommendations(self, results: List[Dict], limit: int = 20) -> List[Dict]:
        recommendations = []

        for r in results:
            if r['final_score'] >= self.buy_threshold:
                r['recommendation'] = 'buy'
                recommendations.append(r)
            elif r['final_score'] >= self.watch_threshold:
                r['recommendation'] = 'watch'
                recommendations.append(r)

        return recommendations[:limit]


stock_selector = StockSelector()
