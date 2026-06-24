import sqlalchemy as sa
e = sa.create_engine('postgresql+psycopg://postgres:1234@localhost:5432/ai_knowledge_spine')
c = e.connect()
c.execute(sa.text('ALTER TABLE sources ALTER COLUMN audience_scope TYPE JSONB USING audience_scope::jsonb;'))
c.execute(sa.text('ALTER TABLE chunks ALTER COLUMN audience_fit TYPE JSONB USING audience_fit::jsonb;'))
c.commit()
print("Converted to JSONB")
