import sqlalchemy as sa

DSN = "postgresql+psycopg://postgres:1234@localhost:5432/ai_knowledge_spine"
e = sa.create_engine(DSN)
with e.begin() as conn:
    conn.execute(sa.text("UPDATE sources SET approval_state = 'approved'"))
    conn.execute(sa.text("UPDATE source_versions SET approval_state = 'approved'"))
    conn.execute(sa.text("UPDATE claims SET approval_state = 'approved'"))
print("Done")
