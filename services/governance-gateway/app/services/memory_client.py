from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Protocol

import httpx

from app.core.config import get_settings


class MemoryClient(Protocol):
    def search(self, payload: dict[str, Any]) -> dict[str, Any]: ...
    def claim_detail(self, claim_id: str) -> dict[str, Any] | None: ...


class HttpMemoryClient:
    def __init__(self, base_url: str) -> None:
        self.base_url = base_url.rstrip("/")

    def search(self, payload: dict[str, Any]) -> dict[str, Any]:
        with httpx.Client(timeout=30.0) as client:
            response = client.post(f"{self.base_url}/memory/search", json=payload)
            response.raise_for_status()
            return response.json()

    def claim_detail(self, claim_id: str) -> dict[str, Any] | None:
        with httpx.Client(timeout=30.0) as client:
            response = client.get(f"{self.base_url}/memory/claims/{claim_id}")
            if response.status_code == 404:
                return None
            response.raise_for_status()
            return response.json()


def _clear_app_modules() -> None:
    for key in list(sys.modules):
        if key == "app" or key.startswith("app."):
            del sys.modules[key]


def _snapshot_app_modules() -> dict[str, object]:
    return {key: value for key, value in sys.modules.items() if key == "app" or key.startswith("app.")}


def _restore_app_modules(snapshot: dict[str, object]) -> None:
    _clear_app_modules()
    sys.modules.update(snapshot)


class InProcessMemoryClient:
    def __init__(self) -> None:
        services_root = Path(__file__).resolve().parents[3]
        self._memory_root = services_root / "memory-api"
        self._session_factory = None
        self._memory_service = None
        self._search_request = None
        self._initialized = False

    def _ensure_memory_modules(self) -> None:
        if self._initialized:
            return
        _clear_app_modules()
        if str(self._memory_root) not in sys.path:
            sys.path.insert(0, str(self._memory_root))
        from app.core.config import get_settings  # type: ignore

        get_settings.cache_clear()
        from app.db.session import SessionLocal  # type: ignore
        from app.schemas.memory import MemorySearchRequest  # type: ignore
        from app.services.memory import MemoryService  # type: ignore

        self._session_factory = SessionLocal
        self._memory_service = MemoryService
        self._search_request = MemorySearchRequest
        self._initialized = True

    def search(self, payload: dict[str, Any]) -> dict[str, Any]:
        snapshot = _snapshot_app_modules()
        try:
            self._ensure_memory_modules()
            with self._session_factory() as session:
                result = self._memory_service(session).search(self._search_request(**payload))
                return result.model_dump()
        finally:
            _restore_app_modules(snapshot)

    def claim_detail(self, claim_id: str) -> dict[str, Any] | None:
        snapshot = _snapshot_app_modules()
        try:
            self._ensure_memory_modules()
            with self._session_factory() as session:
                result = self._memory_service(session).claim_detail(claim_id)
                return result.model_dump() if result else None
        finally:
            _restore_app_modules(snapshot)


def get_memory_client() -> MemoryClient:
    settings = get_settings()
    if settings.memory_api_base_url:
        return HttpMemoryClient(settings.memory_api_base_url)
    return InProcessMemoryClient()
