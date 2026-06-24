from __future__ import annotations

import os
import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


DEFAULT_SQLALCHEMY_URL = "postgresql+psycopg://mobcoderid-296@localhost/ai_knowledge_spine"


def _service_root() -> Path:
    return Path(__file__).resolve().parents[2] / "services" / "memory-api"


def _prepare_imports() -> None:
    service_root = _service_root()
    if str(service_root) not in sys.path:
        sys.path.insert(0, str(service_root))
    for module_name in list(sys.modules):
        if module_name == "app" or module_name.startswith("app."):
            del sys.modules[module_name]


def _database_url() -> str:
    return os.getenv("AKS_DATABASE_URL") or DEFAULT_SQLALCHEMY_URL


@pytest.mark.integration
def test_memory_api_end_to_end_against_live_postgres() -> None:
    os.environ["AKS_DATABASE_URL"] = _database_url()
    _prepare_imports()

    from app.db.models import (  # type: ignore
        ApprovalState,
        Claim,
        ClaimEvidenceLink,
        ClaimRelationship,
        Chunk,
        EvidenceAssessment,
        GraphRelationType,
        Source,
        SourceClass,
        SourceVersion,
        StrengthBand,
        SupportType,
        SensitivityClass,
    )
    from app.db.session import SessionLocal  # type: ignore
    from app.main import app  # type: ignore

    now = datetime.now(UTC)
    source_ids = [
        "LBL-NSCLC-TEST-EMA-2026",
        "DOC-CSR-NSCLC-TEST-2026",
    ]
    version_ids = ["ver-test-lbl-1", "ver-test-csr-1"]
    chunk_ids = ["chk-test-lbl-1", "chk-test-csr-1"]
    claim_ids = ["clm-test-lbl-1", "clm-test-csr-1"]
    relationship_id = "rel-test-1"
    assessment_ids = ["asm-test-1", "asm-test-2"]

    with SessionLocal() as session:
        session.query(ClaimEvidenceLink).filter(ClaimEvidenceLink.claim_id.in_(claim_ids)).delete(synchronize_session=False)
        session.query(ClaimRelationship).filter(ClaimRelationship.relationship_id == relationship_id).delete(synchronize_session=False)
        session.query(EvidenceAssessment).filter(EvidenceAssessment.assessment_id.in_(assessment_ids)).delete(synchronize_session=False)
        session.query(Chunk).filter(Chunk.chunk_id.in_(chunk_ids)).delete(synchronize_session=False)
        session.query(Claim).filter(Claim.claim_id.in_(claim_ids)).delete(synchronize_session=False)
        session.query(SourceVersion).filter(SourceVersion.version_id.in_(version_ids)).delete(synchronize_session=False)
        session.query(Source).filter(Source.source_id.in_(source_ids)).delete(synchronize_session=False)

        session.add_all(
            [
                Source(
                    source_id="LBL-NSCLC-TEST-EMA-2026",
                    source_class=SourceClass.LBL,
                    title="Test DRUG-A label",
                    therapy_area="NSCLC",
                    molecule="DRUG-A",
                    geography="EU / EMA",
                    audience_scope=["HCP", "Internal"],
                    sensitivity_class=SensitivityClass.EXTERNAL,
                    approval_state=ApprovalState.APPROVED,
                    current_version_id=None,
                    hygiene_status="active",
                    created_at=now,
                    updated_at=now,
                ),
                Source(
                    source_id="DOC-CSR-NSCLC-TEST-2026",
                    source_class=SourceClass.DOC_CSR,
                    title="Test CSR",
                    therapy_area="NSCLC",
                    molecule="DRUG-A",
                    geography="EU / EMA",
                    audience_scope=["HCP", "Internal"],
                    sensitivity_class=SensitivityClass.EXTERNAL,
                    approval_state=ApprovalState.APPROVED,
                    current_version_id=None,
                    hygiene_status="active",
                    created_at=now,
                    updated_at=now,
                ),
            ]
        )
        session.flush()
        session.add_all(
            [
                SourceVersion(
                    version_id="ver-test-lbl-1",
                    source_id="LBL-NSCLC-TEST-EMA-2026",
                    version_label="v1",
                    approval_state=ApprovalState.APPROVED,
                    is_latest_approved=True,
                    created_at=now,
                ),
                SourceVersion(
                    version_id="ver-test-csr-1",
                    source_id="DOC-CSR-NSCLC-TEST-2026",
                    version_label="v1",
                    approval_state=ApprovalState.APPROVED,
                    is_latest_approved=True,
                    created_at=now,
                ),
            ]
        )
        session.flush()
        session.query(Source).filter(Source.source_id == "LBL-NSCLC-TEST-EMA-2026").update(
            {"current_version_id": "ver-test-lbl-1"},
            synchronize_session=False,
        )
        session.query(Source).filter(Source.source_id == "DOC-CSR-NSCLC-TEST-2026").update(
            {"current_version_id": "ver-test-csr-1"},
            synchronize_session=False,
        )
        session.flush()

        session.add_all(
            [
                Chunk(
                    chunk_id="chk-test-lbl-1",
                    source_id="LBL-NSCLC-TEST-EMA-2026",
                    version_id="ver-test-lbl-1",
                    text="The recommended dose is 80 mg once daily in first-line metastatic NSCLC within approved EU label boundaries.",
                    claim_type="dose",
                    section_path="2 POSOLOGY",
                    page_start=2,
                    page_end=2,
                    token_count=16,
                    audience_fit=["HCP", "Internal"],
                    geography_fit="EU / EMA",
                    therapy_area="NSCLC",
                    created_at=now,
                ),
                Chunk(
                    chunk_id="chk-test-csr-1",
                    source_id="DOC-CSR-NSCLC-TEST-2026",
                    version_id="ver-test-csr-1",
                    text="DRUG-A improved progression-free survival in EGFR-positive NSCLC in the study population.",
                    claim_type="efficacy",
                    section_path="RESULTS",
                    page_start=5,
                    page_end=5,
                    token_count=12,
                    audience_fit=["HCP", "Internal"],
                    geography_fit="EU / EMA",
                    therapy_area="NSCLC",
                    created_at=now,
                ),
                Claim(
                    claim_id="clm-test-lbl-1",
                    canonical_text="Dose reductions must remain within approved EU label boundaries.",
                    claim_type="dose",
                    molecule_id="DRUG-A",
                    geography_id="EU / EMA",
                    approval_state="approved",
                    primary_source_id="LBL-NSCLC-TEST-EMA-2026",
                    current_evidence_score=0.93,
                    strength_band=StrengthBand.HIGH,
                    created_at=now,
                ),
                Claim(
                    claim_id="clm-test-csr-1",
                    canonical_text="DRUG-A improved progression-free survival in EGFR-positive NSCLC.",
                    claim_type="efficacy",
                    molecule_id="DRUG-A",
                    geography_id="EU / EMA",
                    approval_state="approved",
                    primary_source_id="DOC-CSR-NSCLC-TEST-2026",
                    current_evidence_score=0.87,
                    strength_band=StrengthBand.HIGH,
                    created_at=now,
                ),
            ]
        )
        session.flush()

        session.add_all(
            [
                ClaimEvidenceLink(
                    claim_id="clm-test-lbl-1",
                    chunk_id="chk-test-lbl-1",
                    source_id="LBL-NSCLC-TEST-EMA-2026",
                    support_type=SupportType.PRIMARY,
                    extraction_confidence=0.99,
                    is_primary_support=True,
                ),
                ClaimEvidenceLink(
                    claim_id="clm-test-csr-1",
                    chunk_id="chk-test-csr-1",
                    source_id="DOC-CSR-NSCLC-TEST-2026",
                    support_type=SupportType.PRIMARY,
                    extraction_confidence=0.96,
                    is_primary_support=True,
                ),
                EvidenceAssessment(
                    assessment_id="asm-test-1",
                    claim_id="clm-test-lbl-1",
                    source_prior_score=0.95,
                    recency_score=0.90,
                    approval_score=1.0,
                    sme_score=0.7,
                    consistency_score=0.9,
                    audience_fit_score=1.0,
                    geography_fit_score=1.0,
                    penalty_score=0.0,
                    evidence_score=0.93,
                    strength_band=StrengthBand.HIGH,
                    explanation_json={"reasons": ["Label source present", "Current approved version used"]},
                    scored_at=now,
                ),
                EvidenceAssessment(
                    assessment_id="asm-test-2",
                    claim_id="clm-test-csr-1",
                    source_prior_score=0.78,
                    recency_score=0.90,
                    approval_score=1.0,
                    sme_score=0.6,
                    consistency_score=0.95,
                    audience_fit_score=1.0,
                    geography_fit_score=1.0,
                    penalty_score=0.0,
                    evidence_score=0.87,
                    strength_band=StrengthBand.HIGH,
                    explanation_json={"reasons": ["CSR evidence present"]},
                    scored_at=now,
                ),
                ClaimRelationship(
                    relationship_id="rel-test-1",
                    from_claim_id="clm-test-lbl-1",
                    to_claim_id="clm-test-csr-1",
                    relation_type=GraphRelationType.SUPPORTED_BY,
                    relation_metadata={"reason": "efficacy context supports approved use"},
                    created_at=now,
                ),
            ]
        )
        session.commit()

    with TestClient(app) as client:
        response = client.post(
            "/memory/search",
            json={
                "question": "What is the approved dose for DRUG-A in NSCLC?",
                "user_role": "Medical_Information_Specialist",
                "audience": "HCP",
                "geography": "EU / EMA",
                "therapy_area": "NSCLC",
                "max_sources": 3,
                "min_evidence_score": 0.0,
            },
        )
        assert response.status_code == 200
        body = response.json()
        assert body["decision"] == "allow"
        assert body["ranked_claims"]
        assert body["ranked_claims"][0]["claim_id"] == "clm-test-lbl-1"
        assert any(citation["source_id"] == "LBL-NSCLC-TEST-EMA-2026" for citation in body["citations"])

        query_id = body["query_id"]
        explain = client.post("/memory/explain", json={"query_id": query_id})
        assert explain.status_code == 200
        explain_body = explain.json()
        assert explain_body["policy_gating_outcome"] == "allow"
        assert "LBL-NSCLC-TEST-EMA-2026" in explain_body["selected_sources"]

        claim_detail = client.get("/memory/claims/clm-test-lbl-1")
        assert claim_detail.status_code == 200
        claim_body = claim_detail.json()
        assert claim_body["claim_id"] == "clm-test-lbl-1"
        assert claim_body["supporting_chunks"]
        assert claim_body["latest_evidence_assessment"]["evidence_score"] == 0.93
