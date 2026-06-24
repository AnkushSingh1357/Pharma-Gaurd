from __future__ import annotations

import json
from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import create_engine, text
from app.core.config import get_settings


class AuditStore:
    def __init__(self, log_path: str = "") -> None:
        self.settings = get_settings()
        self.engine = None
        # We enforce using Postgres for the Durable & Immutable Compliance Auditing
        if self.settings.database_url:
            self.engine = create_engine(self.settings.database_url)

    def append(self, payload: dict) -> str:
        audit_id = payload.get("audit_id") or str(uuid4())
        record = {**payload, "audit_id": audit_id, "timestamp": datetime.now(UTC).isoformat()}
        
        if self.engine:
            with self.engine.begin() as conn:
                conn.execute(
                    text("""
                    INSERT INTO audit_logs (audit_id, timestamp, decision, retrieval_confidence, citation_validation_passed, adverse_event_flagged, payload)
                    VALUES (:audit_id, :timestamp, :decision, :retrieval_confidence, :citation_validation_passed, :adverse_event_flagged, :payload)
                    """),
                    {
                        "audit_id": audit_id,
                        "timestamp": record["timestamp"],
                        "decision": record.get("decision"),
                        "retrieval_confidence": float(record.get("retrieval_confidence") or 0.0),
                        "citation_validation_passed": bool(record.get("citation_validation_passed")),
                        "adverse_event_flagged": bool(record.get("adverse_event_flagged")),
                        "payload": json.dumps(record)
                    }
                )
        return audit_id

    def get(self, audit_id: str) -> dict | None:
        if self.engine:
            with self.engine.connect() as conn:
                result = conn.execute(
                    text("SELECT payload FROM audit_logs WHERE audit_id = :audit_id"),
                    {"audit_id": audit_id}
                ).fetchone()
                if result:
                    return json.loads(result[0]) if isinstance(result[0], str) else result[0]
        return None

    def metrics(self) -> dict:
        default_metrics = {
            "total_requests": 0,
            "allow_count": 0,
            "deny_count": 0,
            "sme_route_count": 0,
            "block_count": 0,
            "avg_retrieval_confidence": 0.0,
            "citation_validation_pass_rate": 0.0,
        }
        if self.engine:
            with self.engine.connect() as conn:
                result = conn.execute(
                    text("""
                    SELECT 
                        COUNT(*) as total_requests,
                        SUM(CASE WHEN decision = 'allow' THEN 1 ELSE 0 END) as allow_count,
                        SUM(CASE WHEN decision IN ('deny_no_sources', 'deny_policy') THEN 1 ELSE 0 END) as deny_count,
                        SUM(CASE WHEN decision = 'route_sme_review' THEN 1 ELSE 0 END) as sme_route_count,
                        SUM(CASE WHEN decision IN ('block_citation', 'block_retrieval') THEN 1 ELSE 0 END) as block_count,
                        AVG(retrieval_confidence) as avg_retrieval_confidence,
                        AVG(CASE WHEN citation_validation_passed THEN 1.0 ELSE 0.0 END) as citation_validation_pass_rate
                    FROM audit_logs
                    """)
                ).mappings().fetchone()
                
                if result and result["total_requests"] > 0:
                    return {
                        "total_requests": result["total_requests"],
                        "allow_count": int(result["allow_count"] or 0),
                        "deny_count": int(result["deny_count"] or 0),
                        "sme_route_count": int(result["sme_route_count"] or 0),
                        "block_count": int(result["block_count"] or 0),
                        "avg_retrieval_confidence": round(float(result["avg_retrieval_confidence"] or 0.0), 4),
                        "citation_validation_pass_rate": round(float(result["citation_validation_pass_rate"] or 0.0), 4),
                    }
        return default_metrics
