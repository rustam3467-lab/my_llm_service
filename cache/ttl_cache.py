import hashlib
import json
import time
from typing import Any, Optional

class TTLCache:
    def __init__(self, ttl_seconds: int = 600):
        self.ttl_seconds = ttl_seconds
        self._store: dict[str, tuple[Any, float]] = {}

    @staticmethod
    def build_key(message: str, model: str, temperature: float, system_prompt: str) -> str:
        payload = json.dumps(
            {
                "message": message,
                "model": model,
                "temperature": temperature,
                "system_prompt": system_prompt,
            },
            sort_keys=True,
            ensure_ascii=False,
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def get(self, key: str) -> Optional[Any]:
        item = self._store.get(key)
        if not item:
            return None
        value, expires_at = item
        if time.time() > expires_at:
            del self._store[key]
            return None
        return value

    def set(self, key: str, value: Any) -> None:
        self._store[key] = (value, time.time() + self.ttl_seconds)
