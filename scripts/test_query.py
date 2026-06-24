from app.services.orchestrator import GatewayOrchestrator
from app.services.retrieval_client import get_retrieval_client
from app.schemas.gateway import GatewayAnswerRequest

retrieval_client = get_retrieval_client()
orchestrator = GatewayOrchestrator(retrieval_client=retrieval_client)

import sqlalchemy as sa
e = sa.create_engine('postgresql+psycopg://postgres:1234@localhost:5432/ai_knowledge_spine')
c = e.connect()
res = c.execute(sa.text("SELECT s.source_id, s.geography FROM sources s JOIN source_versions sv ON s.current_version_id = sv.version_id WHERE s.therapy_area = 'NSCLC' AND s.approval_state = 'approved' AND sv.approval_state = 'approved' AND sv.is_latest_approved = True")).fetchall()
print("Without geography filter:", res)

res2 = c.execute(sa.text("SELECT s.source_id, s.geography FROM sources s JOIN source_versions sv ON s.current_version_id = sv.version_id WHERE s.therapy_area = 'NSCLC' AND s.geography = 'EU' AND s.approval_state = 'approved' AND sv.approval_state = 'approved' AND sv.is_latest_approved = True")).fetchall()
print("With EU geography filter:", res2)
