from typing import Dict, List
import logging
from datetime import datetime
import time
import yaml
import os

logger = logging.getLogger(__name__)


class TaskScheduler:
    def __init__(self):
        self.tasks: Dict[str, dict] = {}
        self.last_run: Dict[str, datetime] = {}

    def register(self, name: str, func, schedule: Dict):
        self.tasks[name] = {
            'func': func,
            'schedule': schedule,
            'enabled': True
        }

    def should_run(self, name: str) -> bool:
        if name not in self.tasks:
            return False

        task = self.tasks[name]
        if not task['enabled']:
            return False

        last = self.last_run.get(name)
        if last is None:
            return True

        schedule = task['schedule']
        now = datetime.now()

        interval = schedule.get('interval')
        if interval:
            minutes = schedule.get('minutes', 60)
            return (now - last).total_seconds() > minutes * 60

        hour = schedule.get('hour')
        minute = schedule.get('minute', 0)
        if hour is not None:
            if now.hour == hour and now.minute >= minute:
                return (now - last).total_seconds() > 3600

        return False

    def run_task(self, name: str):
        if name not in self.tasks or not self.should_run(name):
            return

        task = self.tasks[name]
        logger.info(f"Running task: {name}")

        try:
            result = task['func']()
            self.last_run[name] = datetime.now()
            logger.info(f"Task {name} completed")
            return result
        except Exception as e:
            logger.error(f"Task {name} error: {e}")

    def run_all(self):
        for name in self.tasks:
            self.run_task(name)

    def start(self):
        while True:
            self.run_all()
            time.sleep(60)


scheduler = TaskScheduler()


def fetch_realtime_task():
    from data.fetcher.market_api import market_api
    data = market_api.get_realtime_all()
    logger.info(f"Fetched {len(data)} realtime quotes")
    return data


def crawl_social_task():
    from analysis.social.crawler import social_crawler
    from config.settings import settings

    tracked_codes = settings.TRACKED_STOCKS
    data = social_crawler.crawl_all(tracked_codes)

    from data.storage.db import db
    for platform, posts in data.items():
        if posts and isinstance(posts, list):
            for post in posts:
                db.insert('social_posts', post)

    logger.info(f"Crawled social data")
    return data


def run_selection_task():
    from strategy.selector import stock_selector
    from config.settings import settings

    universe = settings.TRACKED_STOCKS or ['000001', '600000', '600519', '000858', '300750']
    results = stock_selector.select(universe)

    from data.storage.db import db
    for r in results[:50]:
        db.insert('selection_records', r)

    logger.info(f"Selection completed: {len(results)} stocks")
    return results


def generate_report_task():
    from report.formatter import report_formatter
    from data.storage.db import db

    hot_topics = db.fetch_all("SELECT * FROM hot_topics ORDER BY hot_score DESC LIMIT 20")
    recommendations = db.fetch_all("SELECT * FROM selection_records ORDER BY final_score DESC LIMIT 20")

    report = report_formatter.generate(hot_topics, recommendations, [])

    report_notifier = __import__('report.notifier', fromlist=['report_notifier']).report_notifier
    report_notifier.notify(report)

    return report


def init_scheduler():
    scheduler.register('fetch_realtime', fetch_realtime_task, {'hour': '9:30-15:00', 'minutes': 5})
    scheduler.register('crawl_social_morning', crawl_social_task, {'hour': 9, 'minute': 0})
    scheduler.register('crawl_social_noon', crawl_social_task, {'hour': 12, 'minute': 30})
    scheduler.register('crawl_social_evening', crawl_social_task, {'hour': 20, 'minute': 0})
    scheduler.register('run_selection', run_selection_task, {'hour': 21, 'minute': 0})
    scheduler.register('generate_report', generate_report_task, {'hour': 21, 'minute': 30})


init_scheduler()
