CREATE TABLE claims (
    claim_id VARCHAR(36) PRIMARY KEY,
    canonical_text TEXT NOT NULL,
    claim_type VARCHAR(64) NOT NULL,
    disease_id VARCHAR(64),
    molecule_id VARCHAR(64),
    population_id VARCHAR(64),
    geography_id VARCHAR(64),
    approval_state VARCHAR(32) NOT NULL,
    sme_validated BOOLEAN NOT NULL DEFAULT FALSE,
    primary_source_id VARCHAR(128) REFERENCES sources(source_id) ON DELETE SET NULL,
    current_evidence_score DOUBLE PRECISION,
    strength_band VARCHAR(16),
    created_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE claim_evidence_links (
    claim_id VARCHAR(36) NOT NULL REFERENCES claims(claim_id) ON DELETE CASCADE,
    chunk_id VARCHAR(36) NOT NULL REFERENCES chunks(chunk_id) ON DELETE CASCADE,
    source_id VARCHAR(128) NOT NULL REFERENCES sources(source_id) ON DELETE CASCADE,
    support_type VARCHAR(32) NOT NULL,
    extraction_confidence DOUBLE PRECISION NOT NULL,
    is_primary_support BOOLEAN NOT NULL DEFAULT FALSE,
    PRIMARY KEY (claim_id, chunk_id)
);

CREATE TABLE claim_relationships (
    relationship_id VARCHAR(36) PRIMARY KEY,
    from_claim_id VARCHAR(36) NOT NULL REFERENCES claims(claim_id) ON DELETE CASCADE,
    to_claim_id VARCHAR(36) NOT NULL REFERENCES claims(claim_id) ON DELETE CASCADE,
    relation_type VARCHAR(64) NOT NULL,
    relation_metadata JSON NOT NULL,
    created_at TIMESTAMPTZ NOT NULL
);

CREATE INDEX ix_claims_claim_type ON claims(claim_type);
CREATE INDEX ix_claims_molecule_id ON claims(molecule_id);
CREATE INDEX ix_claims_geography_id ON claims(geography_id);
CREATE INDEX ix_claims_current_evidence_score ON claims(current_evidence_score);
CREATE INDEX ix_claim_evidence_links_source_id ON claim_evidence_links(source_id);
CREATE INDEX ix_claim_evidence_links_support_type ON claim_evidence_links(support_type);
CREATE INDEX ix_claim_relationships_from_claim_id ON claim_relationships(from_claim_id);
CREATE INDEX ix_claim_relationships_to_claim_id ON claim_relationships(to_claim_id);
CREATE INDEX ix_claim_relationships_relation_type ON claim_relationships(relation_type);
