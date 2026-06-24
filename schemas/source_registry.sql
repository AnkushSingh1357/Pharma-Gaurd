CREATE TABLE sources (
    source_id VARCHAR(128) PRIMARY KEY,
    source_class VARCHAR(32) NOT NULL,
    title VARCHAR(512) NOT NULL,
    therapy_area VARCHAR(128) NOT NULL,
    molecule VARCHAR(128),
    geography VARCHAR(128) NOT NULL,
    audience_scope JSON NOT NULL,
    sensitivity_class VARCHAR(32) NOT NULL,
    approval_state VARCHAR(32) NOT NULL,
    current_version_id VARCHAR(36),
    effective_date DATE,
    expiry_date DATE,
    hygiene_status VARCHAR(32) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE source_versions (
    version_id VARCHAR(36) PRIMARY KEY,
    source_id VARCHAR(128) NOT NULL REFERENCES sources(source_id) ON DELETE CASCADE,
    version_label VARCHAR(128) NOT NULL,
    approval_state VARCHAR(32) NOT NULL,
    approval_date DATE,
    is_latest_approved BOOLEAN NOT NULL DEFAULT FALSE,
    is_superseded BOOLEAN NOT NULL DEFAULT FALSE,
    checksum VARCHAR(128),
    storage_uri VARCHAR(1024),
    parser_status VARCHAR(32) NOT NULL DEFAULT 'pending',
    quarantine_reason TEXT,
    created_at TIMESTAMPTZ NOT NULL
);

ALTER TABLE sources
    ADD CONSTRAINT fk_sources_current_version_id
    FOREIGN KEY (current_version_id)
    REFERENCES source_versions(version_id)
    ON DELETE SET NULL;

CREATE INDEX ix_sources_source_class ON sources(source_class);
CREATE INDEX ix_sources_therapy_area ON sources(therapy_area);
CREATE INDEX ix_sources_geography ON sources(geography);
CREATE INDEX ix_sources_approval_state ON sources(approval_state);
CREATE INDEX ix_sources_hygiene_status ON sources(hygiene_status);
CREATE INDEX ix_source_versions_source_id ON source_versions(source_id);
CREATE INDEX ix_source_versions_approval_state ON source_versions(approval_state);
CREATE INDEX ix_source_versions_is_latest_approved ON source_versions(is_latest_approved);
