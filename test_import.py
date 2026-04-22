#!/usr/bin/env python
import sys

print("Testing Market Agent imports...")

errors = []

try:
    from config.settings import settings
    print("✓ config.settings")
except Exception as e:
    errors.append(f"config.settings: {e}")

try:
    from data.storage.db import db
    print("✓ data.storage.db")
except Exception as e:
    errors.append(f"data.storage.db: {e}")

try:
    from data.storage.cache import cache
    print("✓ data.storage.cache")
except Exception as e:
    errors.append(f"data.storage.cache: {e}")

try:
    from analysis.technical.indicator import tech_indicator
    print("✓ analysis.technical.indicator")
except Exception as e:
    errors.append(f"analysis.technical.indicator: {e}")

try:
    from analysis.technical.trend import trend_analyzer
    print("✓ analysis.technical.trend")
except Exception as e:
    errors.append(f"analysis.technical.trend: {e}")

try:
    from analysis.fundamental.valuation import valuation_analyzer
    print("✓ analysis.fundamental.valuation")
except Exception as e:
    errors.append(f"analysis.fundamental.valuation: {e}")

try:
    from analysis.fundamental.financial import financial_analyzer
    print("✓ analysis.fundamental.financial")
except Exception as e:
    errors.append(f"analysis.fundamental.financial: {e}")

try:
    from analysis.social.sentiment import sentiment_analyzer
    print("✓ analysis.social.sentiment")
except Exception as e:
    errors.append(f"analysis.social.sentiment: {e}")

try:
    from analysis.social.hot_topic import hot_topic_detector
    print("✓ analysis.social.hot_topic")
except Exception as e:
    errors.append(f"analysis.social.hot_topic: {e}")

try:
    from analysis.social.undervalued import undervalued_detector
    print("✓ analysis.social.undervalued")
except Exception as e:
    errors.append(f"analysis.social.undervalued: {e}")

try:
    from strategy.selector import stock_selector
    print("✓ strategy.selector")
except Exception as e:
    errors.append(f"strategy.selector: {e}")

try:
    from signals.generator import signal_generator
    print("✓ signal.generator")
except Exception as e:
    errors.append(f"signal.generator: {e}")

try:
    from signals.risk import risk_manager
    print("✓ signal.risk")
except Exception as e:
    errors.append(f"signal.risk: {e}")

try:
    from signals.portfolio import portfolio
    print("✓ signal.portfolio")
except Exception as e:
    errors.append(f"signal.portfolio: {e}")

try:
    from report.formatter import report_formatter
    print("✓ report.formatter")
except Exception as e:
    errors.append(f"report.formatter: {e}")

try:
    from backtest.engine import backtest_engine
    print("✓ backtest.engine")
except Exception as e:
    errors.append(f"backtest.engine: {e}")

try:
    from backtest.analyzer import backtest_analyzer
    print("✓ backtest.analyzer")
except Exception as e:
    errors.append(f"backtest.analyzer: {e}")

try:
    from monitor.monitor import monitor
    print("✓ monitor.monitor")
except Exception as e:
    errors.append(f"monitor.monitor: {e}")

try:
    from signals.simulator import simulator
    print("✓ signal.simulator")
except Exception as e:
    errors.append(f"signal.simulator: {e}")

try:
    from utils.helpers import extract_stock_code, format_number
    print("✓ utils.helpers")
except Exception as e:
    errors.append(f"utils.helpers: {e}")

print()
if errors:
    print("ERRORS:")
    for e in errors:
        print(f"  - {e}")
    sys.exit(1)
else:
    print("All imports successful!")
    sys.exit(0)
