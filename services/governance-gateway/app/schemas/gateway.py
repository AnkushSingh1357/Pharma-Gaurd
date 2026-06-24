from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class GatewayAnswerRequest(BaseModel):
    question: str
    user_role: str
    audience: str
    geography: str
    therapy_area: str
    min_evidence_score: float = Field(default=0.55, ge=0.0, le=1.0)
    max_sources: int = Field(default=5, ge=1, le=20)
    allowed_source_classes: list[str] | None = None
    policy_profile: str = "mi_standard"


class RetrievalPassRecord(BaseModel):
    pass_index: int
    refined_question: str
    retrieval_confidence: float
    crag_action: str
    memory_decision: str
    claim_count: int


class CitationBinding(BaseModel):
    statement: str
    claim_id: str
    chunk_id: str
    source_id: str
    overlap_score: float
    valid: bool


class GatewayAnswerResponse(BaseModel):
    request_id: str
    decision: str
    policy_outcome: str
    answer_statements: list[str]
    citation_bindings: list[CitationBinding]
    ranked_claims: list[dict]
    citations: list[dict]
    retrieval_passes: list[RetrievalPassRecord]
    explanations: list[str]
    audit_id: str
    adverse_event_flagged: bool = False
    adverse_event_details: dict | None = None
    embedding_model: str = "qwen3-embedding:8b"
    generation_model: str = "groq:llama-3.3-70b-versatile"


class GatewayMetricsResponse(BaseModel):
    total_requests: int
    allow_count: int
    deny_count: int
    sme_route_count: int
    block_count: int
    avg_retrieval_confidence: float
    citation_validation_pass_rate: float
    generated_at: datetime
