from sqlalchemy import create_engine, text
engine = create_engine('postgresql+psycopg://postgres:1234@localhost:5432/ai_knowledge_spine')
with engine.connect() as conn:
    res = conn.execute(text('SELECT version_id, approval_state, is_latest_approved FROM source_versions LIMIT 5;')).fetchall()
    print(res)
