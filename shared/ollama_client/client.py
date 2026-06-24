from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

import httpx


@dataclass(frozen=True)
class OllamaSettings:
    enabled: bool = True
    base_url: str = "http://localhost:11434"
    embedding_model: str = "qwen3-embedding:8b"
    generation_model: str = "qwen3.5:9b"
    request_timeout_seconds: float = 120.0


class OllamaClient:
    def __init__(self, settings: OllamaSettings) -> None:
        self.settings = settings
        self._cached_models: list[str] | None = None

    def list_models(self) -> list[str]:
        if self._cached_models is not None:
            return self._cached_models
        response = httpx.get(
            f"{self.settings.base_url.rstrip('/')}/api/tags",
            timeout=5.0,
        )
        response.raise_for_status()
        self._cached_models = [
            str(item.get("name", "")).strip()
            for item in response.json().get("models", [])
            if item.get("name")
        ]
        return self._cached_models

    def resolved_embedding_model(self) -> str | None:
        if not self.settings.enabled:
            return None
        try:
            models = self.list_models()
        except httpx.HTTPError:
            return None
        configured = self.settings.embedding_model
        return configured if configured in models else None

    def resolved_generation_model(self) -> str | None:
        if not self.settings.enabled:
            return None
        try:
            models = self.list_models()
        except httpx.HTTPError:
            return None
        configured = self.settings.generation_model
        if configured in models:
            return configured
        return None

    def require_generation_model(self) -> str:
        model = self.resolved_generation_model()
        if model:
            return model
        try:
            available = ", ".join(self.list_models()) or "(none)"
        except httpx.HTTPError as exc:
            available = f"Ollama unreachable at {self.settings.base_url}: {exc}"
        raise RuntimeError(
            f"Required Ollama generation model {self.settings.generation_model!r} is not "
            f"registered on the server. Available: {available}. "
            f"Run: ollama pull {self.settings.generation_model} "
            f"and ensure only one Ollama instance listens on {self.settings.base_url} "
            f"(stop Docker Ollama if it shadows port 11434)."
        )

    @property
    def generation_available(self) -> bool:
        if not self.settings.enabled:
            return False
        return self.resolved_generation_model() is not None

    @property
    def model_label(self) -> str:
        resolved = self.resolved_generation_model()
        return f"ollama:{resolved or self.settings.generation_model}"

    @property
    def available(self) -> bool:
        return self.generation_available and self.resolved_embedding_model() is not None

    def embed(self, text: str) -> list[float]:
        model = self.resolved_embedding_model()
        if not model:
            raise RuntimeError(
                f"Required Ollama embedding model {self.settings.embedding_model!r} is not "
                f"registered on {self.settings.base_url}."
            )
        payload = {"model": model, "input": text}
        response = httpx.post(
            f"{self.settings.base_url.rstrip('/')}/api/embed",
            json=payload,
            timeout=self.settings.request_timeout_seconds,
        )
        response.raise_for_status()
        data = response.json()
        embeddings = data.get("embeddings")
        if embeddings and isinstance(embeddings[0], list):
            return [float(value) for value in embeddings[0]]
        embedding = data.get("embedding")
        if isinstance(embedding, list):
            return [float(value) for value in embedding]
        raise ValueError("Ollama embed response did not include embeddings.")

    def generate(
        self,
        prompt: str,
        *,
        system: str | None = None,
        json_mode: bool = False,
        temperature: float = 0.1,
    ) -> str:
        model = self.require_generation_model()
        base = self.settings.base_url.rstrip("/")
        options: dict[str, Any] = {"temperature": temperature}
        if json_mode:
            options["format"] = "json"

        generate_body: dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "stream": False,
            "options": options,
        }
        if system:
            generate_body["system"] = system
        response = httpx.post(
            f"{base}/api/generate",
            json=generate_body,
            timeout=self.settings.request_timeout_seconds,
        )
        if response.status_code == 404:
            messages: list[dict[str, str]] = []
            if system:
                messages.append({"role": "system", "content": system})
            messages.append({"role": "user", "content": prompt})
            chat_body: dict[str, Any] = {
                "model": model,
                "messages": messages,
                "stream": False,
                "options": options,
            }
            response = httpx.post(
                f"{base}/api/chat",
                json=chat_body,
                timeout=self.settings.request_timeout_seconds,
            )
        response.raise_for_status()
        data = response.json()
        if "message" in data:
            content = data["message"].get("content", "")
            return str(content).strip()
        return str(data.get("response", "")).strip()

    def generate_json(self, prompt: str, *, system: str | None = None) -> dict[str, Any]:
        raw = self.generate(prompt, system=system, json_mode=True)
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", raw, flags=re.DOTALL)
            if not match:
                raise
            return json.loads(match.group(0))


def get_ollama_client(
    *,
    enabled: bool = True,
    base_url: str = "http://localhost:11434",
    embedding_model: str = "qwen3-embedding:8b",
    generation_model: str = "qwen3.5:9b",
    request_timeout_seconds: float = 120.0,
) -> OllamaClient:
    return OllamaClient(
        OllamaSettings(
            enabled=enabled,
            base_url=base_url,
            embedding_model=embedding_model,
            generation_model=generation_model,
            request_timeout_seconds=request_timeout_seconds,
        )
    )


@lru_cache
def get_default_ollama_client() -> OllamaClient:
    import os

    return get_ollama_client(
        enabled=os.getenv("OLLAMA_ENABLED", "true").lower() in {"1", "true", "yes"},
        base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
        embedding_model=os.getenv("OLLAMA_EMBEDDING_MODEL", "qwen3-embedding:8b"),
        generation_model=os.getenv("OLLAMA_GENERATION_MODEL", "qwen3.5:9b"),
        request_timeout_seconds=float(os.getenv("OLLAMA_TIMEOUT_SECONDS", "120")),
    )
