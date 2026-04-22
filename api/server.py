from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional, List
import logging

logger = logging.getLogger(__name__)

app = FastAPI(title="Market Agent API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {"message": "Market Agent API", "version": "1.0.0"}


@app.get("/api/v1/quote/{code}")
def get_quote(code: str):
    from data.fetcher.market_api import market_api
    return market_api.get_realtime_quote(code)


@app.get("/api/v1/kline/{code}")
def get_kline(code: str, days: int = Query(60, le=500)):
    from data.fetcher.market_api import market_api
    df = market_api.get_kline(code, days=days)
    if df.empty:
        raise HTTPException(status_code=404, detail="No data found")
    return df.to_dict('records')


@app.get("/api/v1/indicator/{code}")
def get_indicator(code: str):
    from data.fetcher.market_api import market_api
    from analysis.technical.indicator import tech_indicator

    df = market_api.get_kline(code, days=120)
    if df.empty:
        raise HTTPException(status_code=404, detail="No data found")

    df = tech_indicator.calculate(df)
    latest = tech_indicator.get_latest(df)
    return latest


@app.get("/api/v1/hot_topics")
def get_hot_topics(limit: int = Query(20, le=50)):
    from data.fetcher.market_api import market_api
    hot = market_api.get_hot_stocks()
    return hot[:limit]


@app.get("/api/v1/social/{code}")
def get_social(code: str, date: Optional[str] = None):
    from data.storage.db import db
    if date:
        posts = db.fetch_all(
            "SELECT * FROM social_posts WHERE code = ? ORDER BY created_at DESC LIMIT 50",
            (code,)
        )
    else:
        posts = db.fetch_all(
            "SELECT * FROM social_posts WHERE code = ? ORDER BY created_at DESC LIMIT 50",
            (code,)
        )
    return posts


@app.get("/api/v1/selection/daily")
def get_daily_selection(date: Optional[str] = None, limit: int = Query(20, le=100)):
    from data.storage.db import db
    if date:
        results = db.fetch_all(
            "SELECT * FROM selection_records WHERE selection_date = ? ORDER BY final_score DESC LIMIT ?",
            (date, limit)
        )
    else:
        results = db.fetch_all(
            "SELECT * FROM selection_records ORDER BY selection_date DESC, final_score DESC LIMIT ?",
            (limit,)
        )
    return results


@app.get("/api/v1/selection/stocks/{code}")
def get_stock_selection_history(code: str, days: int = Query(30, le=90)):
    from data.storage.db import db
    results = db.fetch_all(
        f"SELECT * FROM selection_records WHERE code = ? ORDER BY selection_date DESC LIMIT {days}",
        (code,)
    )
    return results


@app.get("/api/v1/signal/undervalued")
def get_undervalued_signals(level: Optional[str] = None):
    from data.storage.db import db
    if level:
        signals = db.fetch_all(
            "SELECT * FROM undervalued_signals WHERE signal_level = ? ORDER BY detected_at DESC",
            (level,)
        )
    else:
        signals = db.fetch_all(
            "SELECT * FROM undervalued_signals ORDER BY detected_at DESC LIMIT 50"
        )
    return signals


@app.get("/api/v1/financial/{code}")
def get_financial(code: str):
    from data.fetcher.financial_api import financial_api
    return financial_api.get_financial_data(code)


@app.get("/api/v1/valuation/{code}")
def get_valuation(code: str):
    from data.fetcher.financial_api import financial_api
    return financial_api.get_valuation(code)


@app.get("/api/v1/supply_demand/{code}")
def get_supply_demand(code: str):
    from data.fetcher.market_api import market_api
    from analysis.supply_demand.analyzer import supply_demand_analyzer

    stock_info = market_api.get_stock_info(code)
    if not stock_info:
        return {"error": "stock info not found"}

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

    return supply_demand_analyzer.analyze(stock_data)


@app.post("/api/v1/selection/run")
def run_selection():
    from strategy.selector import stock_selector
    from config.settings import settings

    universe = settings.TRACKED_STOCKS
    if not universe:
        universe = ['600000', '600519', '000001', '000858', '300750']

    results = stock_selector.select(universe)
    recommendations = stock_selector.get_recommendations(results, limit=20)

    from data.storage.db import db
    for r in recommendations:
        db.insert('selection_records', r)

    return {"status": "ok", "count": len(recommendations)}


@app.get("/api/v1/backtest/summary")
def get_backtest_summary():
    from data.storage.db import db
    results = db.fetch_all("""
        SELECT selection_date, COUNT(*) as count, AVG(final_score) as avg_score
        FROM selection_records
        GROUP BY selection_date
        ORDER BY selection_date DESC
        LIMIT 30
    """)
    return results


@app.get("/api/v1/alerts")
def get_alerts(level: Optional[str] = None, limit: int = Query(50, le=100)):
    from monitor.monitor import monitor
    return monitor.get_alerts(level, limit)


@app.get("/api/v1/dragon_tiger")
def get_dragon_tiger(date: Optional[str] = None):
    from strategy.library.DragonTiger import dragon_tiger_strategy
    records = dragon_tiger_strategy.get_dragon_tiger(date)
    return dragon_tiger_strategy.analyze(records)


@app.get("/api/v1/screening")
def screen_stocks(
    min_pe: Optional[float] = None,
    max_pe: Optional[float] = None,
    min_roe: Optional[float] = None,
    min_change: Optional[float] = None,
    max_change: Optional[float] = None
):
    from data.fetcher.market_api import market_api
    from utils.screening import stock_screener

    stocks = market_api.get_realtime_all()
    if not stocks:
        return []

    criteria = {}
    if min_pe is not None and max_pe is not None:
        criteria['pe'] = ('between', [min_pe, max_pe])
    if min_roe is not None:
        criteria['roe'] = ('>=', min_roe)

    if min_change is not None or max_change is not None:
        min_c = min_change if min_change is not None else -100
        max_c = max_change if max_change is not None else 100
        min_change_float = min_c
        max_change_float = max_c

    results = stock_screener.screen(stocks, criteria)
    return results[:100]


def start_server(host: str = "0.0.0.0", port: int = 8000):
    import uvicorn
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    start_server()
