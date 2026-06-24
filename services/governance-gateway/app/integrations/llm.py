from __future__ import annotations

import sys
from functools import lru_cache
from pathlib import Path

_shared = Path(__file__).resolve().parents[4] / "shared"
if str(_shared) not in sys.path:
    sys.path.insert(0, str(_shared))

from app.core.config import get_settings
from app.integrations.fallback_llm import FallbackLLM
from groq_client.client import GroqClient, GroqSettings
from llm_protocol import GenerationLLM
from ollama_client.client import OllamaClient, OllamaSettings


@lru_cache
def get_gateway_embed_ollama() -> OllamaClient:
    """Embeddings only (qwen3-embedding) for hybrid retrieval in memory-api."""
    settings = get_settings()
    return OllamaClient(
        OllamaSettings(
            enabled=settings.ollama_enabled,
            base_url=settings.ollama_base_url,
            embedding_model=settings.ollama_embedding_model,
            generation_model=settings.ollama_synthesis_fallback_model,
            request_timeout_seconds=settings.ollama_timeout_seconds,
        )
    )


@lru_cache
def get_routing_llm() -> GenerationLLM:
    """Fast local model for Self-RAG + CRAG (phi3.5)."""
    settings = get_settings()
    return OllamaClient(
        OllamaSettings(
            enabled=settings.routing_llm_enabled,
            base_url=settings.ollama_base_url,
            embedding_model=settings.ollama_embedding_model,
            generation_model=settings.ollama_routing_model,
            request_timeout_seconds=settings.routing_timeout_seconds,
        )
    )


@lru_cache
def get_synthesis_llm() -> GenerationLLM:
    """Groq llama-3.3-70b primary; Ollama Qwen fallback for synthesis."""
    settings = get_settings()
    groq = GroqClient(
        GroqSettings(
            enabled=settings.groq_enabled,
            api_key=settings.groq_api_key,
            model=settings.groq_model,
            request_timeout_seconds=settings.groq_timeout_seconds,
        )
    )
    ollama_fallback = OllamaClient(
        OllamaSettings(
            enabled=settings.ollama_enabled,
            base_url=settings.ollama_base_url,
            embedding_model=settings.ollama_embedding_model,
            generation_model=settings.ollama_synthesis_fallback_model,
            request_timeout_seconds=settings.ollama_timeout_seconds,
        )
    )
    return FallbackLLM(groq, ollama_fallback)
