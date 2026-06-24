from __future__ import annotations

import threading
from datetime import UTC, datetime
from typing import TypedDict


class CacheEntry(TypedDict):
    response: dict
    timestamp: str


class SemanticCache:
    """
    In-memory semantic cache for latency optimization.
    Stores generated GatewayAnswerResponse (as dict) keyed by governance rules and question.
    """

    def __init__(self, max_size: int = 1000) -> None:
        self.cache: dict[str, CacheEntry] = {}
        self.max_size = max_size
        self.lock = threading.Lock()

    def _generate_key(self, question: str, audience: str, geography: str, policy_profile: str) -> str:
        # Normalize the question: lowercase and strip to ensure "similar" questions hit the cache.
        normalized_q = question.strip().lower()
        return f"{policy_profile}:{audience}:{geography}:{normalized_q}"

    def get(self, question: str, audience: str, geography: str, policy_profile: str) -> dict | None:
        key = self._generate_key(question, audience, geography, policy_profile)
        with self.lock:
            entry = self.cache.get(key)
            if entry:
                return entry["response"]
        return None

    def set(self, question: str, audience: str, geography: str, policy_profile: str, response: dict) -> None:
        key = self._generate_key(question, audience, geography, policy_profile)
        with self.lock:
            if len(self.cache) >= self.max_size and key not in self.cache:
                # FIFO eviction
                first_key = next(iter(self.cache))
                del self.cache[first_key]
            self.cache[key] = {
                "response": response,
                "timestamp": datetime.now(UTC).isoformat()
            }
