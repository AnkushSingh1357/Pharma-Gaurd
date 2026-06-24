from __future__ import annotations

import json
from unittest.mock import patch

import httpx

from ollama_client.client import OllamaClient, OllamaSettings


def _mock_response(payload: dict) -> httpx.Response:
    request = httpx.Request("POST", "http://localhost:11434/api/embed")
    return httpx.Response(200, json=payload, request=request)


def test_embed_parses_embeddings_array() -> None:
    client = OllamaClient(OllamaSettings(enabled=True))
    with patch("httpx.post", return_value=_mock_response({"embeddings": [[0.1, 0.2, 0.3]]})):
        assert client.embed("hello") == [0.1, 0.2, 0.3]


def test_generate_json_extracts_object() -> None:
    client = OllamaClient(OllamaSettings(enabled=True, generation_model="qwen3.5:4b"))
    payload = {"statements": ["A"], "rationale": ["ok"]}
    tags_response = httpx.Response(200, json={"models": [{"name": "qwen3.5:4b"}]}, request=httpx.Request("GET", "http://localhost:11434/api/tags"))
    with patch("httpx.get", return_value=tags_response), patch(
        "httpx.post", return_value=_mock_response({"response": json.dumps(payload)})
    ):
        assert client.generate_json("prompt") == payload


def test_resolved_generation_model_requires_exact_tag() -> None:
    client = OllamaClient(
        OllamaSettings(
            enabled=True,
            generation_model="qwen3.5:9b",
            embedding_model="qwen3-embedding:8b",
        )
    )
    tags_response = httpx.Response(
        200,
        json={"models": [{"name": "qwen3.5:4b"}, {"name": "qwen3-embedding:8b"}]},
        request=httpx.Request("GET", "http://127.0.0.1:11434/api/tags"),
    )
    with patch("httpx.get", return_value=tags_response):
        assert client.resolved_generation_model() is None
        assert client.resolved_embedding_model() == "qwen3-embedding:8b"
