from typing import Dict, List
from collections import defaultdict
import math
import logging
from datetime import datetime, date

logger = logging.getLogger(__name__)


class HotTopicDetector:
    def calculate_hot_score(self, posts: List[Dict]) -> Dict[str, float]:
        if not posts:
            return {}

        stock_posts = defaultdict(list)
        for post in posts:
            code = post.get('code')
            if code:
                stock_posts[code].append(post)

        scores = {}
        for code, sposts in stock_posts.items():
            post_count = len(sposts)
            interaction = sum(
                post.get('likes', 0) + post.get('comments', 0) + post.get('views', 0) 
                for post in sposts
            )
            growth_rate = self._calc_growth_rate(sposts)

            scores[code] = (
                math.log(post_count + 1) * 0.3 +
                math.log(interaction + 1) * 0.4 +
                growth_rate * 0.3
            )

        return dict(sorted(scores.items(), key=lambda x: x[1], reverse=True))

    def _calc_growth_rate(self, posts: List[Dict]) -> float:
        if not posts:
            return 0.0

        try:
            now = datetime.now()
            recent_posts = [p for p in posts if p.get('post_time')]
            if len(recent_posts) < 2:
                return 0.5

            recent_posts.sort(key=lambda x: x['post_time'], reverse=True)
            newest = recent_posts[0]['post_time']
            oldest = recent_posts[-1]['post_time']

            hours_diff = (now - oldest).total_seconds() / 3600
            if hours_diff <= 0:
                return 0.5

            return min(len(recent_posts) / hours_diff, 1.0)
        except Exception:
            return 0.5

    def get_hot_list(self, posts: List[Dict], limit: int = 20) -> List[Dict]:
        scores = self.calculate_hot_score(posts)

        hot_list = []
        for code, score in scores.items():
            hot_list.append({'code': code, 'hot_score': round(score, 2)})

        hot_list.sort(key=lambda x: x['hot_score'], reverse=True)
        return hot_list[:limit]

    def get_platform_hot(self, platform_posts: Dict) -> Dict[str, List[Dict]]:
        result = {}
        for platform, posts in platform_posts.items():
            if posts and isinstance(posts, list):
                result[platform] = self.get_hot_list(posts)
        return result


hot_topic_detector = HotTopicDetector()
