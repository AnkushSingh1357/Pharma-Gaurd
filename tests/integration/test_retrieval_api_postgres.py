from __future__ import annotations

import os
import sys
from datetime import UTC, date, datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


DEFAULT_SQLALCHEMY_URL = "postgresql+psycopg://mobcoderid-296@localhost/ai_knowledge_spine"


def _service_root() -> Path:
    return Path(__file__).resolve().parents[2] / "services" / "retrieval-service"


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
def test_retrieval_api_end_to_end_against_live_postgres() -> None:
    os.environ["AKS_DATABASE_URL"] = _database_url()
    _prepare_imports()

    from app.db.models import (  # type: ignore
        ApprovalState,
        Chunk,
        Claim,
        ClaimEvidenceLink,
        ClaimRelationship,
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
        "LBL-NSCLC-RET-EMA-2026",
        "DOC-CSR-NSCLC-RET-2026",
        "SOP-MED-NSCLC-RET-2026",
    ]
    version_ids = ["ver-ret-lbl-1", "ver-ret-csr-1", "ver-ret-sop-1"]
    chunk_ids = ["chk-ret-lbl-1", "chk-ret-csr-1", "chk-ret-sop-1"]
    claim_ids = ["clm-ret-lbl-1", "clm-ret-csr-1"]
    assessment_ids = ["asm-ret-1", "asm-ret-2"]
    relationship_id = "rel-ret-1"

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
                    source_id="LBL-NSCLC-RET-EMA-2026",
                    source_class=SourceClass.LBL,
                    title="Retrieval test label",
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
                    source_id="DOC-CSR-NSCLC-RET-2026",
                    source_class=SourceClass.DOC_CSR,
                    title="Retrieval test CSR",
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
                    source_id="SOP-MED-NSCLC-RET-2026",
                    source_class=SourceClass.SOP_MED,
                    title="Retrieval test internal SOP",
                    therapy_area="NSCLC",
                    molecule="DRUG-A",
                    geography="EU / EMA",
                    audience_scope=["Internal"],
                    sensitivity_class=SensitivityClass.INTERNAL_ONLY,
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
                    version_id="ver-ret-lbl-1",
                    source_id="LBL-NSCLC-RET-EMA-2026",
                    version_label="v1",
                    approval_state=ApprovalState.APPROVED,
                    approval_date=date(2026, 1, 1),
                    is_latest_approved=True,
                    created_at=now,
                ),
                SourceVersion(
                    version_id="ver-ret-csr-1",
                    source_id="DOC-CSR-NSCLC-RET-2026",
                    version_label="v1",
                    approval_state=ApprovalState.APPROVED,
                    approval_date=date(2026, 1, 2),
                    is_latest_approved=True,
                    created_at=now,
                ),
                SourceVersion(
                    version_id="ver-ret-sop-1",
                    source_id="SOP-MED-NSCLC-RET-2026",
                    version_label="v1",
                    approval_state=ApprovalState.APPROVED,
                    approval_date=date(2026, 1, 3),
                    is_latest_approved=True,
                    created_at=now,
                ),
            ]
        )
        session.flush()
        session.query(Source).filter(Source.source_id == "LBL-NSCLC-RET-EMA-2026").update({"current_version_id": "ver-ret-lbl-1"}, synchronize_session=False)
        session.query(Source).filter(Source.source_id == "DOC-CSR-NSCLC-RET-2026").update({"current_version_id": "ver-ret-csr-1"}, synchronize_session=False)
        session.query(Source).filter(Source.source_id == "SOP-MED-NSCLC-RET-2026").update({"current_version_id": "ver-ret-sop-1"}, synchronize_session=False)
        session.flush()

        session.add_all(
            [
                Chunk(
                    chunk_id="chk-ret-lbl-1",
                    source_id="LBL-NSCLC-RET-EMA-2026",
                    version_id="ver-ret-lbl-1",
                    text="The approved dose is 80 mg once daily in first-line metastatic NSCLC within EU label boundaries.",
                    claim_type="dose",
                    section_path="2 POSOLOGY",
                    page_start=2,
                    page_end=2,
                    token_count=15,
                    audience_fit=["HCP", "Internal"],
                    geography_fit="EU / EMA",
                    therapy_area="NSCLC",
                    created_at=now,
                ),
                Chunk(
                    chunk_id="chk-ret-csr-1",
                    source_id="DOC-CSR-NSCLC-RET-2026",
                    version_id="ver-ret-csr-1",
                    text="Progression-free survival improved in EGFR-positive NSCLC for DRUG-A.",
                    claim_type="efficacy",
                    section_path="RESULTS",
                    page_start=5,
                    page_end=5,
                    token_count=10,
                    audience_fit=["HCP", "Internal"],
                    geography_fit="EU / EMA",
                    therapy_area="NSCLC",
                    created_at=now,
                ),
                Chunk(
                    chunk_id="chk-ret-sop-1",
                    source_id="SOP-MED-NSCLC-RET-2026",
                    version_id="ver-ret-sop-1",
                    text="Internal responders should preserve dose boundaries and medical citation discipline.",
                    claim_type="dose",
                    section_path="DOSING GUIDANCE",
                    page_start=1,
                    page_end=1,
                    token_count=10,
                    audience_fit=["Internal"],
                    geography_fit="EU / EMA",
                    therapy_area="NSCLC",
                    created_at=now,
                ),
                Claim(
                    claim_id="clm-ret-lbl-1",
                    canonical_text="Dose reductions must remain within approved EU label boundaries.",
                    claim_type="dose",
                    molecule_id="DRUG-A",
                    geography_id="EU / EMA",
                    approval_state="approved",
                    primary_source_id="LBL-NSCLC-RET-EMA-2026",
                    current_evidence_score=0.94,
                    strength_band=StrengthBand.HIGH,
                    created_at=now,
                ),
                Claim(
                    claim_id="clm-ret-csr-1",
                    canonical_text="DRUG-A improved progression-free survival in EGFR-positive NSCLC.",
                    claim_type="efficacy",
                    molecule_id="DRUG-A",
                    geography_id="EU / EMA",
                    approval_state="approved",
                    primary_source_id="DOC-CSR-NSCLC-RET-2026",
                    current_evidence_score=0.86,
                    strength_band=StrengthBand.HIGH,
                    created_at=now,
                ),
            ]
        )
        session.flush()

        session.add_all(
            [
                ClaimEvidenceLink(
                    claim_id="clm-ret-lbl-1",
                    chunk_id="chk-ret-lbl-1",
                    source_id="LBL-NSCLC-RET-EMA-2026",
                    support_type=SupportType.PRIMARY,
                    extraction_confidence=0.99,
                    is_primary_support=True,
                ),
                ClaimEvidenceLink(
                    claim_id="clm-ret-csr-1",
                    chunk_id="chk-ret-csr-1",
                    source_id="DOC-CSR-NSCLC-RET-2026",
                    support_type=SupportType.PRIMARY,
                    extraction_confidence=0.95,
                    is_primary_support=True,
                ),
                EvidenceAssessment(
                    assessment_id="asm-ret-1",
                    claim_id="clm-ret-lbl-1",
                    source_prior_score=0.95,
                    recency_score=0.90,
                    approval_score=1.0,
                    sme_score=0.7,
                    consistency_score=0.9,
                    audience_fit_score=1.0,
                    geography_fit_score=1.0,
                    penalty_score=0.0,
                    evidence_score=0.94,
                    strength_band=StrengthBand.HIGH,
                    explanation_json={"reasons": ["Label source present"]},
                    scored_at=now,
                ),
                EvidenceAssessment(
                    assessment_id="asm-ret-2",
                    claim_id="clm-ret-csr-1",
                    source_prior_score=0.78,
                    recency_score=0.90,
                    approval_score=1.0,
                    sme_score=0.6,
                    consistency_score=0.95,
                    audience_fit_score=1.0,
                    geography_fit_score=1.0,
                    penalty_score=0.0,
                    evidence_score=0.86,
                    strength_band=StrengthBand.HIGH,
                    explanation_json={"reasons": ["CSR evidence present"]},
                    scored_at=now,
                ),
                ClaimRelationship(
                    relationship_id="rel-ret-1",
                    from_claim_id="clm-ret-lbl-1",
                    to_claim_id="clm-ret-csr-1",
                    relation_type=GraphRelationType.SUPPORTED_BY,
                    relation_metadata={"reason": "efficacy context supports approved use"},
                    created_at=now,
                ),
            ]
        )
        session.commit()

    with TestClient(app) as client:
        hcp_response = client.post(
            "/retrieval/search",
            json={
                "question": "What is the approved dose for DRUG-A in NSCLC?",
                "user_role": "Medical_Information_Specialist",
                "audience": "HCP",
                "geography": "EU / EMA",
                "therapy_area": "NSCLC",
                "max_sources": 5,
            },
        )
        assert hcp_response.status_code == 200
        hcp_body = hcp_response.json()
        assert hcp_body["decision"]["outcome"] == "allow"
        assert hcp_body["candidates"]
        assert hcp_body["candidates"][0]["source_id"] == "LBL-NSCLC-RET-EMA-2026"
        assert all(candidate["source_id"] != "SOP-MED-NSCLC-RET-2026" for candidate in hcp_body["candidates"])

        internal_response = client.post(
            "/retrieval/search",
            json={
                "question": "What is the approved dose for DRUG-A in NSCLC?",
                "user_role": "Internal_Medical_Reviewer",
                "audience": "Internal",
                "geography": "EU / EMA",
                "therapy_area": "NSCLC",
                "allowed_source_classes": ["SOP-MED"],
                "max_sources": 5,
            },
        )
        assert internal_response.status_code == 200
        internal_body = internal_response.json()
        assert internal_body["decision"]["outcome"] == "route_sme_review"
        assert internal_body["decision"]["label_requirement_satisfied"] is False
        assert internal_body["candidates"] == []
