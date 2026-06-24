from __future__ import annotations

import sys
from functools import lru_cache
from pathlib import Path

# Bootstrap before any ollama_client import (package lives under repo shared/).
_shared = Path(__file__).resolve().parents[4] / "shared"
if str(_shared) not in sys.path:
    sys.path.insert(0, str(_shared))

from app.core.config import get_settings
from ollama_client.client import OllamaClient, OllamaSettings


@lru_cache
def get_gateway_ollama() -> OllamaClient:
    settings = get_settings()
    return OllamaClient(
        OllamaSettings(
            enabled=settings.ollama_enabled,
            base_url=settings.ollama_base_url,
            embedding_model=settings.ollama_embedding_model,
            generation_model=settings.ollama_generation_model,
            request_timeout_seconds=settings.ollama_timeout_seconds,
        )
    )
