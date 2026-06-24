import sys
from pathlib import Path

GATEWAY_ROOT = Path(__file__).resolve().parents[1]
if str(GATEWAY_ROOT) not in sys.path:
    sys.path.insert(0, str(GATEWAY_ROOT))

from app.services.crag_heuristic import HeuristicCragGrader as CorrectiveRagGrader
from app.services.citation_validator import ChunkEvidence, CitationValidator


def test_crag_corrects_low_confidence_on_first_pass() -> None:
    grader = CorrectiveRagGrader(0.55)
    grade = grader.grade(
        {"ranked_claims": [{"evidence_score": 0.4, "strength_band": "Medium"}], "decision": "allow"},
        pass_index=0,
        max_passes=2,
    )
    assert grade.action == "correct"


def test_citation_validator_requires_token_overlap() -> None:
    validator = CitationValidator(overlap_threshold=0.35)
    bindings = validator.validate_statements(
        ["Dose reductions must remain within approved label boundaries."],
        [
            ChunkEvidence(
                claim_id="clm-1",
                chunk_id="chk-1",
                source_id="LBL-1",
                text="Dose reductions must remain within approved label boundaries for NSCLC.",
            )
        ],
    )
    assert bindings[0].valid is True
    assert bindings[0].overlap_score >= 0.35
