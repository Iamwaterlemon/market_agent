from typing import Any, Optional
import json
import logging
import time

logger = logging.getLogger(__name__)


class DummyCache:
    def __init__(self):
        self._cache = {}
        logger.info("Using dummy cache")

    def get(self, key: str) -> Optional[Any]:
        item = self._cache.get(key)
        if item and item.get('expire', 0) > time.time():
            return item.get('value')
        return None

    def set(self, key: str, value: Any, expire: int = 3600) -> None:
        self._cache[key] = {
            'value': value,
            'expire': time.time() + expire
        }

    def delete(self, key: str) -> None:
        self._cache.pop(key, None)

    def get_pattern(self, pattern: str) -> list:
        import fnmatch
        return [
            self.get(k) for k in self._cache.keys()
            if fnmatch.fnmatch(k, pattern)
        ]


class Cache(DummyCache):
    def __init__(self, redis_url: str = None):
        super().__init__()
        logger.info("Cache initialized (dummy mode)")


cache = Cache()
