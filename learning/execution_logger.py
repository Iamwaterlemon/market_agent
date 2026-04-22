import json
import logging
from datetime import datetime, date
from typing import List, Dict, Optional
from data.storage.db import db

logger = logging.getLogger(__name__)


class ExecutionLogger:
    def __init__(self):
        self.db = db

    def log_execution(
        self,
        universe: List[str],
        results: List[Dict],
        weights: Dict[str, float],
        market_context: Optional[Dict] = None,
        status: str = 'success',
        error_message: Optional[str] = None
    ) -> int:
        execution_date = datetime.now().strftime('%Y-%m-%d')

        recommendations_json = json.dumps([
            {
                'code': r.get('code'),
                'name': r.get('name', ''),
                'final_score': r.get('final_score'),
                'recommendation': r.get('recommendation', '')
            }
            for r in results[:50]
        ], ensure_ascii=False)

        data = {
            'execution_date': execution_date,
            'execution_time': datetime.now().isoformat(),
            'universe_size': len(universe),
            'input_params': json.dumps({'universe': universe}),
            'weights_used': json.dumps(weights),
            'total_candidates': len(results),
            'recommendations_count': len(results),
            'recommendations': recommendations_json,
            'market_context': json.dumps(market_context) if market_context else None,
            'status': status,
            'error_message': error_message
        }

        self.db.insert('execution_logs', data)

        log_id = self.db.fetch_one(
            "SELECT id FROM execution_logs WHERE execution_date = ?",
            (execution_date,)
        )
        logger.info(f"Execution logged: {execution_date}, {len(results)} recommendations")

        return log_id['id'] if log_id else 0

    def get_execution_history(self, limit: int = 30) -> List[Dict]:
        return self.db.fetch_all("""
            SELECT id, execution_date, execution_time, universe_size,
                   total_candidates, recommendations_count, status, error_message
            FROM execution_logs
            ORDER BY execution_date DESC
            LIMIT ?
        """, (limit,))

    def get_execution_detail(self, execution_id: int) -> Optional[Dict]:
        return self.db.fetch_one(
            "SELECT * FROM execution_logs WHERE id = ?",
            (execution_id,)
        )

    def get_latest_execution(self) -> Optional[Dict]:
        return self.db.fetch_one("""
            SELECT * FROM execution_logs
            ORDER BY execution_date DESC
            LIMIT 1
        """)

    def get_market_context(self) -> Dict:
        context = {}

        try:
            from data.fetcher.market_api import market_api

            turnover = market_api.get_market_turnover()
            if turnover:
                context['market'] = turnover

            hot = market_api.get_hot_stocks()
            if hot:
                context['hot_stocks'] = hot[:10]

            context['timestamp'] = datetime.now().isoformat()
        except Exception as e:
            logger.warning(f"Failed to get market context: {e}")

        return context


execution_logger = ExecutionLogger()
