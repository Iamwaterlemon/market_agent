import sys
import logging
from datetime import datetime, timedelta
import pandas as pd

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def run_backtest_example():
    from backtest.engine import BacktestEngine
    from backtest.analyzer import BacktestAnalyzer
    from data.fetcher.market_api import market_api
    from strategy.selector import stock_selector

    INITIAL_CAPITAL = 1000000
    START_DATE = (datetime.now() - timedelta(days=365)).strftime('%Y-%m-%d')
    END_DATE = datetime.now().strftime('%Y-%m-%d')

    logger.info(f"回测期间: {START_DATE} ~ {END_DATE}")

    universe = ['600000', '600519', '000001', '000858', '300750', '601318', '600036', '000333']

    logger.info(f"加载股票数据: {universe}")
    price_data = {}
    for code in universe:
        df = market_api.get_kline(code, days=400)
        if not df.empty:
            df = df.rename(columns={
                '日期': 'trade_date',
                '日期': 'trade_date',
            })
            if 'trade_date' not in df.columns:
                continue
            df['trade_date'] = pd.to_datetime(df['trade_date'])
            price_data[code] = df
            logger.info(f"  {code}: {len(df)} 条数据")

    logger.info("生成选股信号...")
    signals = []
    dates = pd.date_range(start=START_DATE, end=END_DATE, freq='5D')

    for d in dates:
        date_str = d.strftime('%Y-%m-%d')
        results = stock_selector.select(universe, date_str)

        for r in results[:3]:
            if r['final_score'] >= 65:
                signals.append({
                    'date': date_str,
                    'code': r['code'],
                    'action': 'buy',
                    'score': r['final_score']
                })

    logger.info(f"生成 {len(signals)} 个信号")

    logger.info("运行回测...")
    engine = BacktestEngine(
        initial_capital=INITIAL_CAPITAL,
        commission_rate=0.0003,
        slippage=0.001
    )

    result = engine.run(signals, price_data, START_DATE, END_DATE, {
        'rebalance_freq': 5,
        'max_positions': 5,
        'stop_loss_pct': -0.07,
        'stop_profit_pct': 0.15
    })

    analyzer = BacktestAnalyzer()
    report = analyzer.generate_report(result)
    print(report)

    return result


if __name__ == '__main__':
    run_backtest_example()
