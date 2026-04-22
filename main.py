import sys
import logging
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def main():
    logger.info("Market Agent starting...")

    from config.settings import settings

    logger.info(f"Config: {settings.APP_NAME}")
    logger.info(f"Weights: technical={settings.TECHNICAL_WEIGHT}, fundamental={settings.FUNDAMENTAL_WEIGHT}, social={settings.SOCIAL_WEIGHT}, supply_demand={settings.SUPPLY_DEMAND_WEIGHT}")

    from data.storage.db import db
    logger.info("Database initialized")

    run_selection()
    generate_report()

    logger.info("Market Agent completed")


def run_selection():
    from strategy.selector import stock_selector
    from config.settings import settings

    universe = settings.TRACKED_STOCKS
    if not universe:
        universe = ['000001', '600000', '600519', '000858', '300750', '601318', '600036', '000333']

    logger.info(f"Selecting from {len(universe)} stocks...")

    results = stock_selector.select(universe)
    recommendations = stock_selector.get_recommendations(results, limit=20)

    from data.storage.db import db
    for r in recommendations:
        db.insert('selection_records', r)

    logger.info(f"Selection completed: {len(recommendations)} recommendations")

    for r in recommendations[:10]:
        logger.info(f"  {r['code']}: {r['final_score']:.1f} ({r['recommendation']})")

    return recommendations


def generate_report():
    from report.formatter import report_formatter
    from data.storage.db import db
    from data.fetcher.market_api import market_api

    hot = market_api.get_hot_stocks()
    hot_formatted = [{'code': h.get('code', ''), 'name': h.get('股票名称', ''), 'hot_score': float(h.get('热度', 0))} for h in hot[:20]]

    recommendations = db.fetch_all("SELECT * FROM selection_records ORDER BY final_score DESC LIMIT 20")

    market_summary = market_api.get_market_turnover()

    report = report_formatter.generate(hot_formatted, recommendations, [], market_summary)

    from report.notifier import report_notifier
    report_notifier.notify(report[:2000])

    logger.info("Report generated")

    return report


if __name__ == '__main__':
    main()
