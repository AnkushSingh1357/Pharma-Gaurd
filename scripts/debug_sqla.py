import sys
sys.path.insert(0, "services/memory-api")

from sqlalchemy import create_engine
from sqlalchemy.orm import Session
import sqlalchemy as sa
from app.services.memory import MemoryService
from app.schemas.memory import MemorySearchRequest

e = create_engine('postgresql+psycopg://postgres:1234@localhost:5432/ai_knowledge_spine', echo=True)
with Session(e) as db:
    db.execute(sa.text("UPDATE claims SET strength_band = 'HIGH' WHERE strength_band = 'High'"))
    db.execute(sa.text("UPDATE evidence_assessments SET strength_band = 'HIGH' WHERE strength_band = 'High'"))
    db.execute(sa.text("UPDATE claims SET strength_band = 'MEDIUM' WHERE strength_band = 'Medium'"))
    db.execute(sa.text("UPDATE evidence_assessments SET strength_band = 'MEDIUM' WHERE strength_band = 'Medium'"))
    db.execute(sa.text("UPDATE claims SET strength_band = 'LOW' WHERE strength_band = 'Low'"))
    db.execute(sa.text("UPDATE evidence_assessments SET strength_band = 'LOW' WHERE strength_band = 'Low'"))
    db.commit()
    
    svc = MemoryService(db)
    payload = MemorySearchRequest(
        question="How does Opdivo work?",
        user_role="test_user",
        audience="HCP",
        therapy_area="NSCLC",
        geography="EU",
        max_sources=5,
        min_evidence_score=0.55,
        allowed_source_classes=["LBL", "GDL", "SOP-MED"]
    )
    res = svc.search(payload)
    print("Explanations:", res.explanations)
    print("Ranked Claims:", res.ranked_claims)
