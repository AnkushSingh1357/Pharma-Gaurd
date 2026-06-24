from __future__ import annotations

import os
import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest


SERVICES_ROOT = Path(__file__).resolve().parents[2]
MEMORY_ROOT = SERVICES_ROOT / "memory-api"
GATEWAY_ROOT = SERVICES_ROOT / "governance-gateway"
_SHARED_DB_PATH = SERVICES_ROOT / "governance-gateway" / ".pytest_memory.db"
os.environ["AKS_DATABASE_URL"] = f"sqlite+pysqlite:///{_SHARED_DB_PATH}"
os.environ["GW_OLLAMA_ENABLED"] = "false"
os.environ["GW_GATEWAY_ANSWERS_PERSIST"] = "false"


def _clear_app_modules() -> None:
    for key in list(sys.modules):
        if key == "app" or key.startswith("app."):
            del sys.modules[key]


def _seed_memory_database() -> None:
    _clear_app_modules()
    if str(MEMORY_ROOT) not in sys.path:
        sys.path.insert(0, str(MEMORY_ROOT))
    from app.core.config import get_settings  # type: ignore

    get_settings.cache_clear()
    if _SHARED_DB_PATH.exists():
        _SHARED_DB_PATH.unlink()
    from app.db.base import Base  # type: ignore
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
    from app.db.session import SessionLocal, engine  # type: ignore

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    now = datetime.now(UTC)
    with SessionLocal() as session:
        session.add_all(
            [
                Source(
                    source_id="LBL-NSCLC-DRUGA-EMA-2024",
                    source_class=SourceClass.LBL,
                    title="DRUG-A label",
                    therapy_area="NSCLC",
                    molecule="DRUG-A",
                    geography="EU / EMA",
                    audience_scope=["HCP", "Internal"],
                    sensitivity_class=SensitivityClass.EXTERNAL,
                    approval_state=ApprovalState.APPROVED,
                    current_version_id="ver-lbl-1",
                    hygiene_status="active",
                    created_at=now,
                    updated_at=now,
                ),
                SourceVersion(
                    version_id="ver-lbl-1",
                    source_id="LBL-NSCLC-DRUGA-EMA-2024",
                    version_label="v1",
                    approval_state=ApprovalState.APPROVED,
                    is_latest_approved=True,
                    created_at=now,
                ),
                Chunk(
                    chunk_id="chk-lbl-1",
                    source_id="LBL-NSCLC-DRUGA-EMA-2024",
                    version_id="ver-lbl-1",
                    text="The recommended dose is 80 mg once daily for first-line metastatic NSCLC.",
                    claim_type="dose",
                    section_path="2 POSOLOGY",
                    page_start=2,
                    page_end=2,
                    token_count=12,
                    audience_fit=["HCP", "Internal"],
                    geography_fit="EU / EMA",
                    therapy_area="NSCLC",
                    created_at=now,
                ),
                Claim(
                    claim_id="clm-lbl-1",
                    canonical_text="Dose reductions must remain within approved label boundaries.",
                    claim_type="dose",
                    molecule_id="DRUG-A",
                    geography_id="EU / EMA",
                    approval_state="approved",
                    primary_source_id="LBL-NSCLC-DRUGA-EMA-2024",
                    current_evidence_score=0.92,
                    strength_band=StrengthBand.HIGH,
                    created_at=now,
                ),
                ClaimEvidenceLink(
                    claim_id="clm-lbl-1",
                    chunk_id="chk-lbl-1",
                    source_id="LBL-NSCLC-DRUGA-EMA-2024",
                    support_type=SupportType.PRIMARY,
                    extraction_confidence=0.99,
                    is_primary_support=True,
                ),
                EvidenceAssessment(
                    assessment_id="asm-1",
                    claim_id="clm-lbl-1",
                    source_prior_score=0.95,
                    recency_score=0.90,
                    approval_score=1.0,
                    sme_score=0.7,
                    consistency_score=0.9,
                    audience_fit_score=1.0,
                    geography_fit_score=1.0,
                    penalty_score=0.0,
                    evidence_score=0.92,
                    strength_band=StrengthBand.HIGH,
                    explanation_json={"reasons": ["Label source present"]},
                    scored_at=now,
                ),
                ClaimRelationship(
                    relationship_id="rel-1",
                    from_claim_id="clm-lbl-1",
                    to_claim_id="clm-lbl-1",
                    relation_type=GraphRelationType.SUPPORTED_BY,
                    relation_metadata={"reason": "self-link for test"},
                    created_at=now,
                ),
            ]
        )
        session.commit()


@pytest.fixture
def gateway_client():
    _seed_memory_database()
    _clear_app_modules()
    sys.path = [entry for entry in sys.path if entry not in {str(MEMORY_ROOT), str(GATEWAY_ROOT)}]
    shared_root = SERVICES_ROOT.parent / "shared"
    if str(shared_root) not in sys.path:
        sys.path.insert(0, str(shared_root))
    sys.path.insert(0, str(GATEWAY_ROOT))
    from app.core.config import get_settings  # type: ignore
    from app.integrations.ollama import get_gateway_ollama  # type: ignore

    get_settings.cache_clear()
    get_gateway_ollama.cache_clear()
    from fastapi.testclient import TestClient
    from app.main import app  # type: ignore

    assert any(route.path == "/gateway/answer" for route in app.routes)
    return TestClient(app)
