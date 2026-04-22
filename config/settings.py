from pydantic_settings import BaseSettings
from typing import List, Optional
import os


class Settings(BaseSettings):
    APP_NAME: str = "Market Agent"
    DEBUG: bool = True
    USE_MOCK_DATA: bool = False # Set to False when network works

    BASE_DIR: str = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    DB_PATH: str = "data/market.db"
    REDIS_URL: str = "redis://localhost:6379"

    TUSHARE_TOKEN: str = ""

    PROXY_POOL: List[str] = []
    REQUEST_DELAY_MIN: float = 1.0
    REQUEST_DELAY_MAX: float = 3.0
    REQUEST_TIMEOUT: int = 30

    TECHNICAL_WEIGHT: float = 0.15
    FUNDAMENTAL_WEIGHT: float = 0.30
    SOCIAL_WEIGHT: float = 0.30
    SUPPLY_DEMAND_WEIGHT: float = 0.25

    MIN_MARKET_CAP: float = 10_000_000
    MIN_VOLUME: float = 1_000_000
    MAX_POSITION_PCT: float = 0.20

    STOP_LOSS_PCT: float = -0.07
    STOP_PROFIT_PCT: float = 0.15

    TRACKED_STOCKS: List[str] = []

    DINGTALK_WEBHOOK: str = ""
    EMAIL_SMTP: str = ""
    EMAIL_FROM: str = ""
    EMAIL_TO: List[str] = []

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
