CREATE TABLE chunk_embeddings (
    chunk_id VARCHAR(36) PRIMARY KEY REFERENCES chunks(chunk_id) ON DELETE CASCADE,
    embedding_id VARCHAR(128) NOT NULL,
    embedding_vector JSON NOT NULL,
    embedding_model VARCHAR(128) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL
);
