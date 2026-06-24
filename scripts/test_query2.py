import sqlalchemy as sa
e = sa.create_engine('postgresql+psycopg://postgres:1234@localhost:5432/ai_knowledge_spine')
c = e.connect()
res = c.execute(sa.text("SELECT s.source_id, s.geography FROM sources s JOIN source_versions sv ON s.current_version_id = sv.version_id WHERE s.therapy_area = 'NSCLC' AND s.geography = 'EU' AND s.approval_state = 'approved' AND sv.approval_state = 'approved' AND sv.is_latest_approved = True AND s.audience_scope @> '[\"HCP\"]'")).fetchall()
print("With HCP audience filter:", res)

res2 = c.execute(sa.text("SELECT s.source_id, s.audience_scope FROM sources s")).fetchall()
print("All audience scopes:", res2)
