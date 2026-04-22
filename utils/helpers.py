from typing import Optional
import re
import logging

logger = logging.getLogger(__name__)


def extract_stock_code(text: str) -> Optional[str]:
    patterns = [
        r'(\d{6})',
        r'sh(\d{6})',
        r'sz(\d{6})',
        r'SH(\d{6})',
        r'SZ(\d{6})',
    ]

    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(1)

    return None


def format_number(num: float, precision: int = 2) -> str:
    if num is None:
        return 'N/A'

    if abs(num) >= 1_0000_0000:
        return f"{num/1_0000_0000:.{precision}f}亿"
    elif abs(num) >= 1_0000:
        return f"{num/1_0000:.{precision}f}万"
    else:
        return f"{num:.{precision}f}"


def parse_percentage(text: str) -> Optional[float]:
    text = text.replace('%', '').replace('％', '')
    try:
        return float(text) / 100
    except:
        return None


def is_trading_time() -> bool:
    from datetime import datetime
    import time

    now = datetime.now()
    hour = now.hour
    minute = now.minute

    if now.weekday() >= 5:
        return False

    if 9 <= hour < 11:
        return True
    elif hour == 11 and minute <= 30:
        return True
    elif 13 <= hour < 15:
        return True

    return False


def get_trading_dates(days: int = 30):
    from datetime import datetime, timedelta

    dates = []
    current = datetime.now()

    while len(dates) < days:
        current -= timedelta(days=1)
        if current.weekday() < 5:
            dates.append(current.strftime('%Y-%m-%d'))

    return dates


def safe_divide(a: float, b: float, default: float = 0) -> float:
    try:
        return a / b if b != 0 else default
    except:
        return default


def safe_compare(a, b, op: str) -> bool:
    try:
        if op == '>':
            return a > b
        elif op == '>=':
            return a >= b
        elif op == '<':
            return a < b
        elif op == '<=':
            return a <= b
        elif op == '==':
            return a == b
        return False
    except:
        return False
