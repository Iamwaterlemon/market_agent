import json
import logging
from datetime import datetime
from typing import List, Dict, Optional
from config.settings import settings
from data.storage.db import db

logger = logging.getLogger(__name__)


class WeightOptimizer:
    def __init__(self):
        self.db = db
        self.default_weights = {
            'technical': 0.15,
            'fundamental': 0.30,
            'social': 0.30,
            'supply_demand': 0.25
        }

    def get_current_weights(self) -> Dict[str, float]:
        return {
            'technical': settings.TECHNICAL_WEIGHT,
            'fundamental': settings.FUNDAMENTAL_WEIGHT,
            'social': settings.SOCIAL_WEIGHT,
            'supply_demand': settings.SUPPLY_DEMAND_WEIGHT
        }

    def get_latest_version(self) -> int:
        result = self.db.fetch_one("SELECT MAX(version) as v FROM model_weights")
        return result['v'] if result and result['v'] else 0

    def save_weights(
        self,
        weights: Dict[str, float],
        total_return: float = 0,
        win_rate: float = 0,
        total_trades: int = 0,
        is_active: bool = False
    ) -> int:
        version = self.get_latest_version() + 1

        data = {
            'version': version,
            'technical_weight': weights.get('technical'),
            'fundamental_weight': weights.get('fundamental'),
            'social_weight': weights.get('social'),
            'supply_demand_weight': weights.get('supply_demand'),
            'total_return': total_return,
            'win_rate': win_rate,
            'total_trades': total_trades,
            'period_start': datetime.now().strftime('%Y-%m-%d'),
            'is_active': is_active
        }

        self.db.insert('model_weights', data)

        if is_active:
            self.db.execute("""
                UPDATE model_weights
                WHERE id != (SELECT MAX(id) FROM model_weights WHERE is_active = 1)
                  AND is_active = 1
            """)

        logger.info(f"Saved weights version {version}: {weights}")
        return version

    def update_weights_from_feedback(self) -> Dict[str, float]:
        from learning.feedback_engine import feedback_engine
        from learning.price_tracker import price_tracker

        feedback_summary = feedback_engine.get_feedback_summary()
        tracking_summary = price_tracker.get_tracking_summary()

        current = self.get_current_weights()
        feedback_score = feedback_summary.get('total_score', 0)
        win_rate = feedback_summary.get('win_rate', 0)

        adjusted_weights = current.copy()
        adjustment_step = 0.02

        if feedback_score > 50:
            if 'fundamental' in current and 'technical' in current:
                if current['fundamental'] < current['technical']:
                    adjusted_weights['fundamental'] = min(0.40, current['fundamental'] + adjustment_step)
                    adjusted_weights['technical'] = max(0.10, current['technical'] - adjustment_step)
        elif feedback_score < -30:
            if 'fundamental' in current and 'technical' in current:
                if current['fundamental'] > current['technical']:
                    adjusted_weights['fundamental'] = max(0.20, current['fundamental'] - adjustment_step)
                    adjusted_weights['technical'] = min(0.25, current['technical'] + adjustment_step)

        total_return = tracking_summary.get('avg_return', 0)

        self.save_weights(
            adjusted_weights,
            total_return=total_return,
            win_rate=win_rate,
            total_trades=feedback_summary.get('total_trades', 0),
            is_active=True
        )

        logger.info(f"Updated weights from feedback: {adjusted_weights}")
        return adjusted_weights

    def get_weights_history(self, limit: int = 20) -> List[Dict]:
        return self.db.fetch_one("""
            SELECT * FROM model_weights
            ORDER BY version DESC
            LIMIT ?
        """, (limit,))

    def get_active_weights(self) -> Optional[Dict]:
        return self.db.fetch_one("""
            SELECT * FROM model_weights
            WHERE is_active = 1
            ORDER BY version DESC
            LIMIT 1
        """)

    def reset_to_default(self) -> Dict[str, float]:
        self.save_weights(self.default_weights, is_active=True)
        logger.info("Reset weights to default")
        return self.default_weights

    def calculate_optimal_weights(self) -> Dict[str, float]:
        from learning.feedback_engine import feedback_engine
        from learning.execution_logger import execution_logger

        feedback_history = feedback_engine.get_feedback_history(limit=100)

        if len(feedback_history) < 10:
            return self.get_current_weights()

        performance_by_weights = {}

        executions = execution_logger.get_execution_history(limit=50)
        for exec_log in executions:
            if not exec_log:
                continue

            exec_id = exec_log.get('id')
            if not exec_id:
                continue

            weights_used_str = exec_log.get('weights_used')
            if not weights_used_str:
                continue

            try:
                weights_used = json.loads(weights_used_str)
            except:
                continue

            weight_key = json.dumps(weights_used, sort_keys=True)

            feedbacks = self.db.fetch_all("""
                SELECT * FROM feedback_records
                WHERE execution_id = ?
            """, (exec_id,))

            if not feedbacks:
                continue

            wins = sum(1 for f in feedbacks if f['actual_return'] > 0)
            total = len(feedbacks)
            win_rate = wins / total if total > 0 else 0

            avg_return = sum(f['actual_return'] for f in feedbacks) / total if total > 0 else 0

            if weight_key not in performance_by_weights:
                performance_by_weights[weight_key] = {
                    'weights': weights_used,
                    'win_rate': win_rate,
                    'avg_return': avg_return,
                    'total_trades': total
                }

        if not performance_by_weights:
            return self.get_current_weights()

        best = max(
            performance_by_weights.items(),
            key=lambda x: x[1]['win_rate'] * 0.6 + x[1]['avg_return'] * 0.4
        )

        logger.info(f"Calculated optimal weights: {best[1]['weights']}")
        return best[1]['weights']


weight_optimizer = WeightOptimizer()
