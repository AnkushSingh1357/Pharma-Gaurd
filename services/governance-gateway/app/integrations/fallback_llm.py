from __future__ import annotations

from typing import Any

from llm_protocol import GenerationLLM


class FallbackLLM:
    """Try primary LLM (e.g. Groq), then fallback (e.g. Ollama Qwen)."""

    def __init__(self, primary: GenerationLLM, fallback: GenerationLLM) -> None:
        self.primary = primary
        self.fallback = fallback
        self._last_model_label = "none"

    @property
    def generation_available(self) -> bool:
        return self.primary.generation_available or self.fallback.generation_available

    @property
    def model_label(self) -> str:
        if self._last_model_label == "none":
            return f"{self.primary.model_label} (fallback: {self.fallback.model_label})"
        return self._last_model_label

    def generate(
        self,
        prompt: str,
        *,
        system: str | None = None,
        json_mode: bool = False,
        temperature: float = 0.1,
    ) -> str:
        errors: list[str] = []
        if self.primary.generation_available:
            try:
                text = self.primary.generate(
                    prompt, system=system, json_mode=json_mode, temperature=temperature
                )
                self._last_model_label = self.primary.model_label
                return text
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{self.primary.model_label}: {exc}")
        if self.fallback.generation_available:
            text = self.fallback.generate(
                prompt, system=system, json_mode=json_mode, temperature=temperature
            )
            self._last_model_label = self.fallback.model_label
            if errors:
                self._last_model_label = f"{self._last_model_label} (fallback after {self.primary.model_label})"
            return text
        raise RuntimeError("No synthesis LLM available. " + "; ".join(errors))

    def generate_json(self, prompt: str, *, system: str | None = None) -> dict[str, Any]:
        errors: list[str] = []
        if self.primary.generation_available:
            try:
                payload = self.primary.generate_json(prompt, system=system)
                self._last_model_label = self.primary.model_label
                return payload
            except Exception as exc:  # noqa: BLE001
                errors.append(f"{self.primary.model_label}: {exc}")
        if self.fallback.generation_available:
            payload = self.fallback.generate_json(prompt, system=system)
            self._last_model_label = self.fallback.model_label
            if errors:
                self._last_model_label = f"{self._last_model_label} (fallback after {self.primary.model_label})"
            return payload
        raise RuntimeError("No synthesis LLM available. " + "; ".join(errors))
