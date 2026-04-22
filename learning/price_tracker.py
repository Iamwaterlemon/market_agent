import logging
from datetime import datetime, date, timedelta
from typing import List, Dict, Optional
from data.storage.db import db

logger = logging.getLogger(__name__)


class PriceTracker:
    def __init__(self):
        self.db = db
        self.verify_threshold_days = 90
        self.stop_loss_pct = -10
        self.stop_gain_pct = 20

    def track_recommendations(
        self,
        recommendations: List[Dict],
        execution_date: str = None
    ) -> int:
        if execution_date is None:
            execution_date = datetime.now().strftime('%Y-%m-%d')

        tracked_count = 0

        for rec in recommendations:
            code = rec.get('code')
            if not code:
                continue

            try:
                from data.fetcher.market_api import market_api
                quote = market_api.get_realtime_quote(code)

                if not quote or not quote.get('price'):
                    continue

                entry_price = quote.get('price')
                name = quote.get('name', '')

                data = {
                    'execution_date': execution_date,
                    'code': code,
                    'name': name,
                    'entry_price': entry_price,
                    'entry_date': execution_date,
                    'current_price': entry_price,
                    'latest_date': execution_date,
                    'holding_days': 0,
                    'return_pct': 0,
                    'status': 'holding'
                }

                self.db.insert('price_tracking', data)
                tracked_count += 1

            except Exception as e:
                logger.error(f"Failed to track {code}: {e}")

        logger.info(f"Tracked {tracked_count} recommendations from {execution_date}")
        return tracked_count

    def update_prices(self) -> int:
        updated = 0

        holdings = self.db.fetch_all("""
            SELECT * FROM price_tracking
            WHERE status = 'holding'
        """)

        for h in holdings:
            code = h['code']
            entry_price = h['entry_price']
            entry_date = h['entry_date']

            try:
                from data.fetcher.market_api import market_api
                quote = market_api.get_realtime_quote(code)

                if not quote or not quote.get('price'):
                    continue

                current_price = quote.get('price')
                holding_days = (datetime.now().date() - datetime.strptime(entry_date, '%Y-%m-%d').date()).days

                if entry_price and entry_price > 0:
                    return_pct = (current_price - entry_price) / entry_price * 100
                else:
                    return_pct = 0

                status = 'holding'
                if return_pct <= self.stop_loss_pct:
                    status = 'stopped_loss'
                elif return_pct >= self.stop_gain_pct:
                    status = 'stopped_gain'

                data = {
                    'id': h['id'],
                    'current_price': current_price,
                    'latest_date': datetime.now().strftime('%Y-%m-%d'),
                    'holding_days': holding_days,
                    'return_pct': round(return_pct, 2),
                    'status': status
                }

                self.db.insert('price_tracking', data)
                updated += 1

            except Exception as e:
                logger.error(f"Failed to update price for {code}: {e}")

        logger.info(f"Updated prices for {updated} holdings")
        return updated

    def verify_returns(self, holding_days: int = 90) -> List[Dict]:
        verified_records = []

        cutoff_date = (datetime.now() - timedelta(days=holding_days)).strftime('%Y-%m-%d')

        records = self.db.fetch_all("""
            SELECT * FROM price_tracking
            WHERE verified = 0
              AND status = 'holding'
              AND entry_date <= ?
              AND holding_days >= ?
        """, (cutoff_date, holding_days))

        for r in records:
            try:
                code = r['code']
                entry_price = r['entry_price']

                from data.fetcher.market_api import market_api
                quote = market_api.get_realtime_quote(code)

                if not quote or not quote.get('price'):
                    continue

                current_price = quote.get('price')
                actual_return = (current_price - entry_price) / entry_price * 100 if entry_price > 0 else 0

                self.db.execute("""
                    UPDATE price_tracking
                    SET current_price = ?, return_pct = ?, verified = 1,
                        verified_at = ?, status = 'verified'
                    WHERE id = ?
                """, (current_price, round(actual_return, 2), datetime.now().isoformat(), r['id']))

                r['actual_return'] = actual_return
                r['verified_at'] = datetime.now().isoformat()
                verified_records.append(r)

            except Exception as e:
                logger.error(f"Failed to verify {code}: {e}")

        logger.info(f"Verified {len(verified_records)} records")
        return verified_records

    def get_holdings(self, status: str = None) -> List[Dict]:
        if status:
            return self.db.fetch_all("""
                SELECT * FROM price_tracking
                WHERE status = ?
                ORDER BY entry_date DESC
            """, (status,))
        return self.db.fetch_all("""
            SELECT * FROM price_tracking
            ORDER BY entry_date DESC
        """)

    def get_tracking_summary(self) -> Dict:
        total = self.db.fetch_one("SELECT COUNT(*) as cnt FROM price_tracking")
        holding = self.db.fetch_one(
            "SELECT COUNT(*) as cnt FROM price_tracking WHERE status = 'holding'"
        )
        verified = self.db.fetch_one(
            "SELECT COUNT(*) as cnt FROM price_tracking WHERE verified = 1"
        )

        avg_return = self.db.fetch_one("""
            SELECT AVG(return_pct) as avg FROM price_tracking WHERE verified = 1
        """)

        return {
            'total': total['cnt'] if total else 0,
            'holding': holding['cnt'] if holding else 0,
            'verified': verified['cnt'] if verified else 0,
            'avg_return': avg_return['avg'] if avg_return and avg_return['avg'] else 0
        }

    def manual_close(self, code: str, execution_date: str, current_price: float) -> bool:
        record = self.db.fetch_one("""
            SELECT * FROM price_tracking
            WHERE code = ? AND execution_date = ?
        """, (code, execution_date))

        if not record:
            return False

        entry_price = record['entry_price']
        return_pct = (current_price - entry_price) / entry_price * 100 if entry_price > 0 else 0

        self.db.execute("""
            UPDATE price_tracking
            SET current_price = ?, return_pct = ?, status = 'manual_close',
                verified = 1, verified_at = ?
            WHERE id = ?
        """, (current_price, round(return_pct, 2), datetime.now().isoformat(), record['id']))

        return True


price_tracker = PriceTracker()
