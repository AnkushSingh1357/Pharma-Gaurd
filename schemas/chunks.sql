CREATE TABLE chunks (
    chunk_id VARCHAR(36) PRIMARY KEY,
    source_id VARCHAR(128) NOT NULL REFERENCES sources(source_id) ON DELETE CASCADE,
    version_id VARCHAR(36) NOT NULL REFERENCES source_versions(version_id) ON DELETE CASCADE,
    text TEXT NOT NULL,
    claim_type VARCHAR(64) NOT NULL,
    section_path VARCHAR(512) NOT NULL,
    page_start INTEGER NOT NULL,
    page_end INTEGER NOT NULL,
    token_count INTEGER NOT NULL,
    audience_fit JSON NOT NULL,
    geography_fit VARCHAR(128) NOT NULL,
    therapy_area VARCHAR(128) NOT NULL,
    embedding_id VARCHAR(128),
    created_at TIMESTAMPTZ NOT NULL
);

CREATE INDEX ix_chunks_source_id ON chunks(source_id);
CREATE INDEX ix_chunks_version_id ON chunks(version_id);
CREATE INDEX ix_chunks_claim_type ON chunks(claim_type);
CREATE INDEX ix_chunks_therapy_area ON chunks(therapy_area);
CREATE INDEX ix_chunks_geography_fit ON chunks(geography_fit);
