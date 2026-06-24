from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from uuid import uuid4

from psycopg.types.json import Json

logger = logging.getLogger(__name__)


def _load_repo_env() -> None:
    env_file = Path(__file__).resolve().parents[4] / ".env"
    if not env_file.exists():
        return
    for raw_line in env_file.read_text().splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


def _postgres_dsn(database_url: str) -> str | None:
    url = database_url.strip()
    if not url or url.startswith("sqlite"):
        return None
    if url.startswith("postgresql+psycopg://"):
        return url.replace("postgresql+psycopg://", "postgresql://", 1)
    if url.startswith("postgresql://"):
        return url
    return None


class GatewayAnswerStore:
    """Persist full gateway responses to Postgres ``gateway_answers`` (not eval_cases)."""

    def __init__(self, *, database_url: str = "", enabled: bool = True) -> None:
        _load_repo_env()
        self.enabled = enabled
        self._dsn = _postgres_dsn(database_url or os.getenv("AKS_DATABASE_URL", ""))

    @property
    def available(self) -> bool:
        return self.enabled and self._dsn is not None

    def save(
        self,
        *,
        request: dict,
        response: dict,
        answer_id: str | None = None,
    ) -> str:
        if not self.available:
            return answer_id or str(uuid4())
        record_id = answer_id or str(uuid4())
        question = str(request.get("question") or "")
        try:
            import psycopg

            with psycopg.connect(self._dsn) as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        INSERT INTO gateway_answers (
                            answer_id, request_id, question, user_role, audience,
                            geography, therapy_area, policy_profile, decision,
                            policy_outcome, retrieval_confidence,
                            citation_validation_passed, embedding_model,
                            generation_model, response_json
                        ) VALUES (
                            %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                        )
                        ON CONFLICT (answer_id) DO UPDATE SET
                            response_json = EXCLUDED.response_json,
                            decision = EXCLUDED.decision,
                            policy_outcome = EXCLUDED.policy_outcome
                        """,
                        (
                            record_id,
                            response.get("request_id"),
                            question,
                            request.get("user_role"),
                            request.get("audience"),
                            request.get("geography"),
                            request.get("therapy_area"),
                            request.get("policy_profile"),
                            response.get("decision"),
                            response.get("policy_outcome"),
                            _retrieval_confidence(response),
                            _citation_validation_passed(response),
                            response.get("embedding_model"),
                            response.get("generation_model"),
                            Json(response),
                        ),
                    )
                conn.commit()
        except Exception:
            logger.exception("Failed to persist gateway answer %s", record_id)
            return record_id
        return record_id

    def get(self, answer_id: str) -> dict | None:
        if not self.available:
            return None
        import psycopg

        with psycopg.connect(self._dsn) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT answer_id, request_id, question, decision, policy_outcome,
                           retrieval_confidence, citation_validation_passed,
                           embedding_model, generation_model, response_json, created_at
                    FROM gateway_answers
                    WHERE answer_id = %s
                    """,
                    (answer_id,),
                )
                row = cur.fetchone()
        if not row:
            return None
        (
            aid,
            request_id,
            question,
            decision,
            policy_outcome,
            retrieval_confidence,
            citation_passed,
            embedding_model,
            generation_model,
            response_json,
            created_at,
        ) = row
        payload = response_json if isinstance(response_json, dict) else json.loads(response_json)
        return {
            "answer_id": aid,
            "request_id": request_id,
            "question": question,
            "decision": decision,
            "policy_outcome": policy_outcome,
            "retrieval_confidence": retrieval_confidence,
            "citation_validation_passed": citation_passed,
            "embedding_model": embedding_model,
            "generation_model": generation_model,
            "created_at": created_at.isoformat() if hasattr(created_at, "isoformat") else str(created_at),
            "response": payload,
        }


def _retrieval_confidence(response: dict) -> float | None:
    passes = response.get("retrieval_passes") or []
    if not passes:
        return None
    return float(passes[-1].get("retrieval_confidence", 0.0))


def _citation_validation_passed(response: dict) -> bool:
    bindings = response.get("citation_bindings") or []
    if not bindings:
        return False
    return all(bool(item.get("valid")) for item in bindings)
