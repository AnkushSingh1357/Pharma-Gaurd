from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

_REPO_ENV = Path(__file__).resolve().parents[4] / ".env"


class Settings(BaseSettings):
    app_name: str = "AI Knowledge Spine Governance Gateway"
    environment: str = "local"
    memory_api_base_url: str = Field(
        default="",
        description="When empty, the gateway uses an in-process memory client for local/tests.",
    )
    audit_log_path: str = Field(
        default="",
        description="Optional JSONL path for durable audit records. Empty uses in-memory store.",
    )
    database_url: str = Field(
        default="",
        validation_alias=AliasChoices("GW_DATABASE_URL", "AKS_DATABASE_URL"),
        description="Postgres URL for gateway_answers persistence.",
    )
    gateway_answers_persist: bool = Field(
        default=True,
        description="When true, full responses are stored in Postgres gateway_answers.",
    )
    retrieval_confidence_threshold: float = Field(default=0.55, ge=0.0, le=1.0)
    citation_overlap_threshold: float = Field(default=0.50, ge=0.0, le=1.0)
    max_retrieval_passes: int = Field(default=2, ge=1, le=4)
    ollama_enabled: bool = True
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_embedding_model: str = "qwen3-embedding:8b"
    ollama_generation_model: str = "qwen3.5:9b"
    ollama_routing_model: str = Field(
        default="phi3.5:latest",
        description="Ollama model for Self-RAG and CRAG (fast local JSON tasks).",
    )
    ollama_synthesis_fallback_model: str = Field(
        default="qwen3.5:9b",
        description="Ollama fallback when Groq synthesis fails.",
    )
    ollama_timeout_seconds: float = Field(default=120.0, gt=0)
    routing_llm_enabled: bool = True
    routing_timeout_seconds: float = Field(default=45.0, gt=0)
    ollama_fallback_heuristics: bool = True
    groq_enabled: bool = True
    groq_api_key: str = Field(
        default="",
        validation_alias=AliasChoices("GW_GROQ_API_KEY", "GROQ_API_KEY"),
        description="Groq API key.",
    )
    groq_model: str = "llama-3.3-70b-versatile"
    groq_timeout_seconds: float = Field(default=60.0, gt=0)

    model_config = SettingsConfigDict(
        env_prefix="GW_",
        env_file=str(_REPO_ENV),
        extra="ignore",
        populate_by_name=True,
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
