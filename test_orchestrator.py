import sys
import os

base_dir = os.path.abspath(os.path.dirname(__file__))
sys.path.insert(0, os.path.join(base_dir, "services", "governance-gateway"))

from app.services.orchestrator import GatewayOrchestrator
from app.schemas.gateway import GatewayAnswerRequest

orchestrator = GatewayOrchestrator()

payload = GatewayAnswerRequest(
    question="How does neoadjuvant Opdivo plus chemotherapy work before surgery for lung cancer?",
    user_role="HCP",
    audience="HCP",
    geography="EU",
    therapy_area="NSCLC",
    min_evidence_score=0.40,
    max_sources=3,
    policy_profile="internal_review",
)
orchestrator.crag.confidence_threshold = 0.50

response = orchestrator.answer(payload)
print("Decision:", response.decision)
print("Explanations:", response.explanations)
