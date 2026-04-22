import sqlite3
from typing import Any, Dict, List, Optional, Tuple
from contextlib import contextmanager
import pandas as pd
from datetime import datetime, date
import logging
import os

logger = logging.getLogger(__name__)


class Database:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()

    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _init_db(self):
        with self._connect() as conn:
            cursor = conn.cursor()

            cursor.executescript("""
                CREATE TABLE IF NOT EXISTS kline_daily (
                    id INTEGER PRIMARY KEY,
                    code VARCHAR(10) NOT NULL,
                    trade_date DATE NOT NULL,
                    open DECIMAL(10,2),
                    high DECIMAL(10,2),
                    low DECIMAL(10,2),
                    close DECIMAL(10,2),
                    volume BIGINT,
                    amount DECIMAL(20,2),
                    amplitude DECIMAL(10,2),
                    change_pct DECIMAL(10,2),
                    turnover_rate DECIMAL(10,4),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(code, trade_date)
                );

                CREATE TABLE IF NOT EXISTS indicator_cache (
                    id INTEGER PRIMARY KEY,
                    code VARCHAR(10) NOT NULL,
                    trade_date DATE NOT NULL,
                    ma5 DECIMAL(10,2),
                    ma10 DECIMAL(10,2),
                    ma20 DECIMAL(10,2),
                    ma60 DECIMAL(10,2),
                    ma120 DECIMAL(10,2),
                    ma250 DECIMAL(10,2),
                    dif DECIMAL(10,4),
                    dea DECIMAL(10,4),
                    macd DECIMAL(10,4),
                    k DECIMAL(10,4),
                    d DECIMAL(10,4),
                    j DECIMAL(10,4),
                    rsi DECIMAL(10,4),
                    boll_upper DECIMAL(10,2),
                    boll_mid DECIMAL(10,2),
                    boll_lower DECIMAL(10,2),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(code, trade_date)
                );

                CREATE TABLE IF NOT EXISTS realtime_quotes (
                    code VARCHAR(10) PRIMARY KEY,
                    name VARCHAR(50),
                    price DECIMAL(10,2),
                    change_pct DECIMAL(10,2),
                    volume BIGINT,
                    amount DECIMAL(20,2),
                    bid1_price DECIMAL(10,2),
                    ask1_price DECIMAL(10,2),
                    update_time TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS financial_metrics (
                    id INTEGER PRIMARY KEY,
                    code VARCHAR(10) NOT NULL,
                    report_date DATE NOT NULL,
                    total_revenue DECIMAL(20,2),
                    revenue DECIMAL(20,2),
                    profit DECIMAL(20,2),
                    total_assets DECIMAL(20,2),
                    total_liabilities DECIMAL(20,2),
                    equity DECIMAL(20,2),
                    roe DECIMAL(10,4),
                    gross_margin DECIMAL(10,4),
                    net_margin DECIMAL(10,4),
                    debt_ratio DECIMAL(10,4),
                    profit_growth DECIMAL(10,4),
                    revenue_growth DECIMAL(10,4),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(code, report_date)
                );

                CREATE TABLE IF NOT EXISTS valuation (
                    id INTEGER PRIMARY KEY,
                    code VARCHAR(10) NOT NULL,
                    trade_date DATE NOT NULL,
                    pe DECIMAL(10,2),
                    pb DECIMAL(10,2),
                    ps DECIMAL(10,2),
                    pcf DECIMAL(10,2),
                    dividend_yield DECIMAL(10,4),
                    market_cap DECIMAL(20,2),
                    free_cap DECIMAL(20,2),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(code, trade_date)
                );

                CREATE TABLE IF NOT EXISTS stock_info (
                    code VARCHAR(10) PRIMARY KEY,
                    name VARCHAR(50),
                    industry VARCHAR(50),
                    sector VARCHAR(50),
                    market VARCHAR(20),
                    list_date DATE,
                    total_shares BIGINT,
                    free_shares BIGINT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS social_posts (
                    id INTEGER PRIMARY KEY,
                    code VARCHAR(10),
                    platform VARCHAR(20) NOT NULL,
                    post_id VARCHAR(50),
                    title VARCHAR(200),
                    content TEXT,
                    author VARCHAR(50),
                    post_time TIMESTAMP,
                    likes INT DEFAULT 0,
                    comments INT DEFAULT 0,
                    views BIGINT DEFAULT 0,
                    url VARCHAR(500),
                    sentiment DECIMAL(5,4),
                    sentiment_reason TEXT,
                    is_hot BOOLEAN DEFAULT FALSE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(platform, post_id)
                );

                CREATE TABLE IF NOT EXISTS hot_topics (
                    id INTEGER PRIMARY KEY,
                    code VARCHAR(10) NOT NULL,
                    platform VARCHAR(20) NOT NULL,
                    stat_date DATE NOT NULL,
                    hour_stat INT,
                    post_count INT,
                    interaction_count BIGINT,
                    hot_score DECIMAL(10,4),
                    bullish_ratio DECIMAL(10,4),
                    avg_sentiment DECIMAL(10,4),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(code, platform, stat_date, hour_stat)
                );

                CREATE TABLE IF NOT EXISTS undervalued_signals (
                    id INTEGER PRIMARY KEY,
                    code VARCHAR(10) NOT NULL,
                    signal_type VARCHAR(30) NOT NULL,
                    signal_level VARCHAR(10),
                    description TEXT,
                    detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    expires_at TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS selection_records (
                    id INTEGER PRIMARY KEY,
                    selection_date DATE NOT NULL,
                    code VARCHAR(10) NOT NULL,
                    name VARCHAR(50),
                    final_score DECIMAL(10,4),
                    tech_score DECIMAL(10,4),
                    fund_score DECIMAL(10,4),
                    social_score DECIMAL(10,4),
                    supply_demand_score DECIMAL(10,4),
                    hot_rank INT,
                    recommendation TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(selection_date, code)
                );

                CREATE TABLE IF NOT EXISTS strategy_config (
                    id INTEGER PRIMARY KEY,
                    strategy_name VARCHAR(50),
                    params TEXT,
                    weights TEXT,
                    is_active BOOLEAN DEFAULT TRUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );

                CREATE INDEX IF NOT EXISTS idx_kline_code_date ON kline_daily(code, trade_date);
                CREATE INDEX IF NOT EXISTS idx_indicator_code_date ON indicator_cache(code, trade_date);
                CREATE INDEX IF NOT EXISTS idx_social_date ON social_posts(code, created_at);
                CREATE INDEX IF NOT EXISTS idx_selection_date ON selection_records(selection_date);

                CREATE TABLE IF NOT EXISTS execution_logs (
                    id INTEGER PRIMARY KEY,
                    execution_date DATE NOT NULL,
                    execution_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    universe_size INT,
                    input_params TEXT,
                    weights_used TEXT,
                    total_candidates INT,
                    recommendations_count INT,
                    recommendations TEXT,
                    market_context TEXT,
                    status VARCHAR(20) DEFAULT 'success',
                    error_message TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(execution_date)
                );

                CREATE TABLE IF NOT EXISTS price_tracking (
                    id INTEGER PRIMARY KEY,
                    execution_date DATE NOT NULL,
                    code VARCHAR(10) NOT NULL,
                    name VARCHAR(50),
                    entry_price DECIMAL(10,2),
                    entry_date DATE,
                    current_price DECIMAL(10,2),
                    latest_date DATE,
                    holding_days INT DEFAULT 0,
                    return_pct DECIMAL(10,4) DEFAULT 0,
                    status VARCHAR(20) DEFAULT 'holding',
                    verified BOOLEAN DEFAULT FALSE,
                    verified_at TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(execution_date, code)
                );

                CREATE TABLE IF NOT EXISTS feedback_records (
                    id INTEGER PRIMARY KEY,
                    execution_id INT,
                    code VARCHAR(10) NOT NULL,
                    feedback_type VARCHAR(20) NOT NULL,
                    reward_score DECIMAL(10,2),
                    reason TEXT,
                    expected_return DECIMAL(10,4),
                    actual_return DECIMAL(10,4),
                    verified_return DECIMAL(10,4),
                    holding_days INT,
                    verified_at TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(execution_id) REFERENCES execution_logs(id)
                );

                CREATE TABLE IF NOT EXISTS model_weights (
                    id INTEGER PRIMARY KEY,
                    version INT NOT NULL,
                    technical_weight DECIMAL(10,4),
                    fundamental_weight DECIMAL(10,4),
                    social_weight DECIMAL(10,4),
                    supply_demand_weight DECIMAL(10,4),
                    total_return DECIMAL(10,4) DEFAULT 0,
                    win_rate DECIMAL(10,4) DEFAULT 0,
                    total_trades INT DEFAULT 0,
                    period_start DATE,
                    period_end DATE,
                    is_active BOOLEAN DEFAULT FALSE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(version)
                );

                CREATE TABLE IF NOT EXISTS knowledge_base (
                    id INTEGER PRIMARY KEY,
                    case_type VARCHAR(50) NOT NULL,
                    title VARCHAR(200),
                    content TEXT NOT NULL,
                    market_context TEXT,
                    weights_used TEXT,
                    outcome TEXT,
                    return_pct DECIMAL(10,4),
                    win BOOLEAN,
                    tags TEXT,
                    embedding_id VARCHAR(100),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );

                CREATE INDEX IF NOT EXISTS idx_execution_date ON execution_logs(execution_date);
                CREATE INDEX IF NOT EXISTS idx_price_tracking_code ON price_tracking(code);
                CREATE INDEX IF NOT EXISTS idx_price_tracking_status ON price_tracking(status);
                CREATE INDEX IF NOT EXISTS idx_feedback_code ON feedback_records(code);
                CREATE INDEX IF NOT EXISTS idx_knowledge_type ON knowledge_base(case_type);
            """)

    def execute(self, sql: str, params: Tuple = ()) -> sqlite3.Cursor:
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(sql, params)
            return cursor

    def fetch_one(self, sql: str, params: Tuple = ()) -> Optional[Dict]:
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(sql, params)
            row = cursor.fetchone()
            return dict(row) if row else None

    def fetch_all(self, sql: str, params: Tuple = ()) -> List[Dict]:
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.execute(sql, params)
            rows = cursor.fetchall()
            return [dict(row) for row in rows]

    def to_dataframe(self, sql: str, params: Tuple = ()) -> pd.DataFrame:
        with self._connect() as conn:
            return pd.read_sql_query(sql, conn, params=params)

    def insert(self, table: str, data: Dict) -> None:
        cols = ", ".join(data.keys())
        placeholders = ", ".join(["?" for _ in data])
        sql = f"INSERT OR REPLACE INTO {table} ({cols}) VALUES ({placeholders})"
        self.execute(sql, tuple(data.values()))

    def insert_batch(self, table: str, data_list: List[Dict]) -> None:
        if not data_list:
            return
        cols = ", ".join(data_list[0].keys())
        placeholders = ", ".join(["?" for _ in data_list[0]])
        sql = f"INSERT OR REPLACE INTO {table} ({cols}) VALUES ({placeholders})"
        with self._connect() as conn:
            cursor = conn.cursor()
            cursor.executemany(sql, [tuple(d.values()) for d in data_list])


db = Database("data/market.db")
