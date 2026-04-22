import json
import logging
import os
from datetime import datetime
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)

try:
    import chromadb
    from chromadb.config import Settings
    CHROMADB_AVAILABLE = True
except ImportError:
    CHROMADB_AVAILABLE = False
    logger.warning("ChromaDB not available, RAG system will use text search fallback")

try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False
    logger.warning("sentence-transformers not available")


class RAGSystem:
    def __init__(self):
        self.db = None
        self.collection = None
        self.embedding_model = None

        if CHROMADB_AVAILABLE:
            try:
                root = os.environ.get('MARKET_AGENT_ROOT', '/mnt/e/project/open_project/market_agent')
                persist_dir = os.path.join(root, 'data', 'chroma_db')

                os.makedirs(persist_dir, exist_ok=True)

                self.client = chromadb.PersistentClient(path=persist_dir)
                self.collection = self.client.get_or_create_collection(
                    name="market_knowledge",
                    metadata={"description": "Market Agent knowledge base"}
                )

                if SENTENCE_TRANSFORMERS_AVAILABLE:
                    try:
                        self.embedding_model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
                    except Exception as e:
                        logger.warning(f"Failed to load embedding model: {e}")

            except Exception as e:
                logger.warning(f"Failed to initialize ChromaDB: {e}")

    def _get_embedding(self, text: str) -> Optional[List[float]]:
        if self.embedding_model:
            try:
                return self.embedding_model.encode(text).tolist()
            except Exception as e:
                logger.error(f"Embedding error: {e}")
        return None

    def add_case(
        self,
        case_type: str,
        title: str,
        content: str,
        market_context: Optional[Dict] = None,
        weights_used: Optional[Dict] = None,
        outcome: Optional[str] = None,
        return_pct: Optional[float] = None,
        win: Optional[bool] = None,
        tags: Optional[List[str]] = None
    ) -> int:
        from data.storage.db import db

        embedding_id = None
        if self.collection and content:
            embedding = self._get_embedding(content)
            if embedding:
                doc_id = f"case_{datetime.now().strftime('%Y%m%d%H%M%S')}"
                self.collection.add(
                    documents=[content],
                    embeddings=[embedding],
                    ids=[doc_id]
                )
                embedding_id = doc_id

        data = {
            'case_type': case_type,
            'title': title,
            'content': content,
            'market_context': json.dumps(market_context) if market_context else None,
            'weights_used': json.dumps(weights_used) if weights_used else None,
            'outcome': outcome,
            'return_pct': return_pct,
            'win': win,
            'tags': json.dumps(tags) if tags else None,
            'embedding_id': embedding_id
        }

        db.insert('knowledge_base', data)

        record = db.fetch_one("SELECT MAX(id) as id FROM knowledge_base")
        logger.info(f"Added knowledge case: {case_type}, {title}")

        return record['id'] if record else 0

    def search_similar(self, query: str, limit: int = 5) -> List[Dict]:
        if self.collection and self._get_embedding(query):
            try:
                results = self.collection.query(
                    query_texts=[query],
                    n_results=limit
                )

                if results and results.get('ids') and results['ids'][0]:
                    case_ids = results['ids'][0]
                    from data.storage.db import db

                    cases = []
                    for cid in case_ids:
                        case = db.fetch_one("""
                            SELECT * FROM knowledge_base
                            WHERE embedding_id = ?
                        """, (cid,))
                        if case:
                            cases.append(case)

                    if cases:
                        return cases
            except Exception as e:
                logger.error(f"Vector search error: {e}")

        return self._text_search(query, limit)

    def _text_search(self, query: str, limit: int = 5) -> List[Dict]:
        from data.storage.db import db

        keyword = f"%{query}%"

        results = db.fetch_all("""
            SELECT * FROM knowledge_base
            WHERE content LIKE ? OR title LIKE ? OR tags LIKE ?
            ORDER BY created_at DESC
            LIMIT ?
        """, (keyword, keyword, keyword, limit))

        return results

    def get_knowledge_stats(self) -> Dict:
        from data.storage.db import db

        total = db.fetch_one("SELECT COUNT(*) as cnt FROM knowledge_base")

        success = db.fetch_one("""
            SELECT COUNT(*) as cnt FROM knowledge_base WHERE win = 1
        """)

        by_type = db.fetch_all("""
            SELECT case_type, COUNT(*) as cnt
            FROM knowledge_base
            GROUP BY case_type
        """)

        return {
            'total_cases': total['cnt'] if total else 0,
            'success_cases': success['cnt'] if success else 0,
            'by_type': {r['case_type']: r['cnt'] for r in by_type}
        }

    def get_recent_cases(self, limit: int = 20) -> List[Dict]:
        from data.storage.db import db

        return db.fetch_all("""
            SELECT id, case_type, title, outcome, return_pct, win, created_at
            FROM knowledge_base
            ORDER BY created_at DESC
            LIMIT ?
        """, (limit,))

    def add_execution_case(
        self,
        execution_log: Dict,
        verified_records: List[Dict]
    ):
        for rec in verified_records:
            win = rec.get('actual_return', 0) > 0

            self.add_case(
                case_type='execution_result',
                title=f"选股执行 - {rec.get('code')}",
                content=f"股票代码: {rec.get('code')}, "
                        f"入场价: {rec.get('entry_price')}, "
                        f"收益: {rec.get('actual_return', 0):.2f}%, "
                        f"持仓天数: {rec.get('holding_days')}天",
                market_context=json.loads(execution_log.get('market_context', '{}')) if execution_log.get('market_context') else None,
                weights_used=json.loads(execution_log.get('weights_used', '{}')) if execution_log.get('weights_used') else None,
                outcome='盈利' if win else '亏损',
                return_pct=rec.get('actual_return'),
                win=win,
                tags=['execution', 'verified']
            )

    def generate_insights(self) -> str:
        from learning.feedback_engine import feedback_engine
        from learning.price_tracker import price_tracker
        from learning.weight_optimizer import weight_optimizer

        summary = feedback_engine.get_feedback_summary()
        tracking = price_tracker.get_tracking_summary()
        weights = weight_optimizer.get_current_weights()

        insights = []
        insights.append(f"系统累计处理 {summary['total_trades']} 次选股决策")
        insights.append(f"胜率: {summary['win_rate']}%")
        insights.append(f"当前权重: 技术面{weights['technical']}, 基本面{weights['fundamental']}, 舆情{weights['social']}, 供需{weights['supply_demand']}")

        if summary['win_rate'] > 60:
            insights.append("系统表现优秀，建议保持当前策略")
        elif summary['win_rate'] < 40:
            insights.append("系统表现不佳，建议调整权重配置")

        return "\n".join(insights)


rag_system = RAGSystem()
