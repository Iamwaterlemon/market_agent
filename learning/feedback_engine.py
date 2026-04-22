import json
import logging
from datetime import datetime
from typing import List, Dict, Optional
from data.storage.db import db

logger = logging.getLogger(__name__)


class FeedbackEngine:
    def __init__(self):
        self.db = db
        self.positive_threshold = 10
        self.negative_threshold = -10
        self.rewards = {
            'excellent': 50,
            'good': 20,
            'positive': 10,
        }
        self.penalties = {
            'severe': -30,
            'bad': -20,
            'negative': -10,
        }

    def calculate_feedback(
        self,
        code: str,
        actual_return: float,
        holding_days: int,
        execution_id: Optional[int] = None
    ) -> Dict:
        feedback_type = 'neutral'
        reward_score = 0
        reason = ''

        if actual_return >= 50:
            feedback_type = 'positive'
            reward_score = self.rewards['excellent']
            reason = f'优秀收益: {actual_return:.1f}%'
        elif actual_return >= 20:
            feedback_type = 'positive'
            reward_score = self.rewards['good']
            reason = f'良好收益: {actual_return:.1f}%'
        elif actual_return >= self.positive_threshold:
            feedback_type = 'positive'
            reward_score = self.rewards['positive']
            reason = f'正收益: {actual_return:.1f}%'
        elif actual_return <= -20:
            feedback_type = 'negative'
            reward_score = self.penalties['bad']
            reason = f'较大亏损: {actual_return:.1f}%'
        elif actual_return <= self.negative_threshold:
            feedback_type = 'negative'
            reward_score = self.penalties['negative']
            reason = f'负收益: {actual_return:.1f}%'
        else:
            feedback_type = 'neutral'
            reward_score = 0
            reason = f'持平: {actual_return:.1f}%'

        data = {
            'execution_id': execution_id,
            'code': code,
            'feedback_type': feedback_type,
            'reward_score': reward_score,
            'reason': reason,
            'actual_return': actual_return,
            'holding_days': holding_days,
            'verified_at': datetime.now().isoformat()
        }

        self.db.insert('feedback_records', data)

        logger.info(f"Feedback for {code}: {feedback_type}, score: {reward_score}")

        return {
            'code': code,
            'feedback_type': feedback_type,
            'reward_score': reward_score,
            'reason': reason,
            'actual_return': actual_return
        }

    def process_verified_records(self) -> List[Dict]:
        verified = self.db.fetch_all("""
            SELECT pt.*, el.weights_used
            FROM price_tracking pt
            LEFT JOIN execution_logs el ON el.execution_date = pt.execution_date
            WHERE pt.verified = 1
              AND NOT EXISTS (
                  SELECT 1 FROM feedback_records fr
                  WHERE fr.code = pt.code AND fr.execution_id = el.id
              )
        """)

        results = []
        for v in verified:
            feedback = self.calculate_feedback(
                code=v['code'],
                actual_return=v['return_pct'],
                holding_days=v['holding_days'],
                execution_id=v['execution_date']
            )
            results.append(feedback)

        return results

    def get_feedback_summary(self) -> Dict:
        total = self.db.fetch_one("SELECT COUNT(*) as cnt FROM feedback_records")

        positive = self.db.fetch_one("""
            SELECT COUNT(*) as cnt, SUM(reward_score) as total_score
            FROM feedback_records WHERE feedback_type = 'positive'
        """)

        negative = self.db.fetch_one("""
            SELECT COUNT(*) as cnt, SUM(reward_score) as total_score
            FROM feedback_records WHERE feedback_type = 'negative'
        """)

        total_score = self.db.fetch_one("""
            SELECT SUM(reward_score) as total FROM feedback_records
        """)

        wins = self.db.fetch_one("""
            SELECT COUNT(*) as cnt FROM feedback_records
            WHERE actual_return > 0
        """)

        total_trades = self.db.fetch_one("""
            SELECT COUNT(*) as cnt FROM feedback_records
            WHERE actual_return IS NOT NULL
        """)

        win_rate = 0
        if total_trades and total_trades['cnt'] > 0 and wins and wins['cnt']:
            win_rate = wins['cnt'] / total_trades['cnt'] * 100

        return {
            'total_records': total['cnt'] if total else 0,
            'positive_count': positive['cnt'] if positive else 0,
            'negative_count': negative['cnt'] if negative else 0,
            'total_score': total_score['total'] if total_score and total_score['total'] else 0,
            'win_rate': round(win_rate, 2),
            'total_trades': total_trades['cnt'] if total_trades else 0
        }

    def get_feedback_history(self, limit: int = 50) -> List[Dict]:
        return self.db.fetch_all("""
            SELECT * FROM feedback_records
            ORDER BY created_at DESC
            LIMIT ?
        """, (limit,))

    def get_recent_performance(self, days: int = 30) -> Dict:
        cutoff = datetime.now().strftime('%Y-%m-%d')

        recent = self.db.fetch_all("""
            SELECT * FROM feedback_records
            WHERE created_at >= ?
            ORDER BY created_at DESC
        """, (cutoff,))

        if not recent:
            return {'total': 0, 'positive': 0, 'negative': 0, 'score': 0, 'win_rate': 0}

        wins = sum(1 for r in recent if r['actual_return'] > 0)
        total = len(recent)
        score = sum(r['reward_score'] for r in recent)

        return {
            'total': total,
            'positive': sum(1 for r in recent if r['feedback_type'] == 'positive'),
            'negative': sum(1 for r in recent if r['feedback_type'] == 'negative'),
            'score': score,
            'win_rate': round(wins / total * 100, 2) if total > 0 else 0
        }


feedback_engine = FeedbackEngine()
