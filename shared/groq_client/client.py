from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

import httpx


@dataclass(frozen=True)
class GroqSettings:
    enabled: bool = True
    api_key: str = ""
    model: str = "llama-3.3-70b-versatile"
    base_url: str = "https://api.groq.com/openai/v1"
    request_timeout_seconds: float = 60.0


class GroqClient:
    """OpenAI-compatible chat client for Groq (used for answer synthesis)."""

    def __init__(self, settings: GroqSettings) -> None:
        self.settings = settings

    @property
    def generation_available(self) -> bool:
        return self.settings.enabled and bool(self.settings.api_key.strip())

    @property
    def model_label(self) -> str:
        return f"groq:{self.settings.model}"

    def generate(
        self,
        prompt: str,
        *,
        system: str | None = None,
        json_mode: bool = False,
        temperature: float = 0.1,
    ) -> str:
        if not self.generation_available:
            raise RuntimeError("Groq is disabled or GROQ_API_KEY is missing.")
        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        body: dict[str, Any] = {
            "model": self.settings.model,
            "messages": messages,
            "temperature": temperature,
        }
        if json_mode:
            body["response_format"] = {"type": "json_object"}
        response = httpx.post(
            f"{self.settings.base_url.rstrip('/')}/chat/completions",
            headers={
                "Authorization": f"Bearer {self.settings.api_key}",
                "Content-Type": "application/json",
            },
            json=body,
            timeout=self.settings.request_timeout_seconds,
        )
        response.raise_for_status()
        data = response.json()
        choices = data.get("choices") or []
        if not choices:
            raise ValueError("Groq response had no choices.")
        content = choices[0].get("message", {}).get("content", "")
        return str(content).strip()

    def generate_json(self, prompt: str, *, system: str | None = None) -> dict[str, Any]:
        raw = self.generate(prompt, system=system, json_mode=True)
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", raw, flags=re.DOTALL)
            if not match:
                raise
            return json.loads(match.group(0))
