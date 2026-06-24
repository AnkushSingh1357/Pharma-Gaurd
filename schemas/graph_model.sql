CREATE TABLE diseases (
    disease_id VARCHAR(64) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    therapy_area VARCHAR(128) NOT NULL
);

CREATE TABLE molecules (
    molecule_id VARCHAR(64) PRIMARY KEY,
    name VARCHAR(255) NOT NULL
);

CREATE TABLE populations (
    population_id VARCHAR(64) PRIMARY KEY,
    name VARCHAR(255) NOT NULL
);

CREATE TABLE geographies (
    geography_id VARCHAR(64) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    regulatory_scope VARCHAR(128) NOT NULL
);

CREATE TABLE studies (
    study_id VARCHAR(64) PRIMARY KEY,
    title VARCHAR(255) NOT NULL
);

CREATE TABLE endpoints (
    endpoint_id VARCHAR(64) PRIMARY KEY,
    name VARCHAR(255) NOT NULL
);

CREATE TABLE safety_risks (
    risk_id VARCHAR(64) PRIMARY KEY,
    name VARCHAR(255) NOT NULL
);

CREATE TABLE claims (
    claim_id VARCHAR(36) PRIMARY KEY,
    canonical_text TEXT NOT NULL,
    claim_type VARCHAR(64) NOT NULL,
    disease_id VARCHAR(64) REFERENCES diseases(disease_id) ON DELETE SET NULL,
    molecule_id VARCHAR(64) REFERENCES molecules(molecule_id) ON DELETE SET NULL,
    population_id VARCHAR(64) REFERENCES populations(population_id) ON DELETE SET NULL,
    geography_id VARCHAR(64) REFERENCES geographies(geography_id) ON DELETE SET NULL,
    approval_state VARCHAR(32) NOT NULL,
    primary_source_id VARCHAR(128),
    created_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE claim_study_links (
    claim_id VARCHAR(36) NOT NULL REFERENCES claims(claim_id) ON DELETE CASCADE,
    study_id VARCHAR(64) NOT NULL REFERENCES studies(study_id) ON DELETE CASCADE,
    PRIMARY KEY (claim_id, study_id)
);

CREATE TABLE claim_endpoint_links (
    claim_id VARCHAR(36) NOT NULL REFERENCES claims(claim_id) ON DELETE CASCADE,
    endpoint_id VARCHAR(64) NOT NULL REFERENCES endpoints(endpoint_id) ON DELETE CASCADE,
    PRIMARY KEY (claim_id, endpoint_id)
);

CREATE TABLE claim_risk_links (
    claim_id VARCHAR(36) NOT NULL REFERENCES claims(claim_id) ON DELETE CASCADE,
    risk_id VARCHAR(64) NOT NULL REFERENCES safety_risks(risk_id) ON DELETE CASCADE,
    PRIMARY KEY (claim_id, risk_id)
);

CREATE TABLE molecule_disease_links (
    molecule_id VARCHAR(64) NOT NULL REFERENCES molecules(molecule_id) ON DELETE CASCADE,
    disease_id VARCHAR(64) NOT NULL REFERENCES diseases(disease_id) ON DELETE CASCADE,
    relation_type VARCHAR(64) NOT NULL,
    PRIMARY KEY (molecule_id, disease_id)
);

CREATE TABLE claim_relationships (
    relationship_id VARCHAR(36) PRIMARY KEY,
    from_claim_id VARCHAR(36) NOT NULL REFERENCES claims(claim_id) ON DELETE CASCADE,
    to_claim_id VARCHAR(36) NOT NULL REFERENCES claims(claim_id) ON DELETE CASCADE,
    relation_type VARCHAR(64) NOT NULL,
    relation_metadata JSON NOT NULL,
    created_at TIMESTAMPTZ NOT NULL
);

CREATE INDEX ix_claim_relationships_from_claim_id ON claim_relationships(from_claim_id);
CREATE INDEX ix_claim_relationships_to_claim_id ON claim_relationships(to_claim_id);
CREATE INDEX ix_claim_relationships_relation_type ON claim_relationships(relation_type);
