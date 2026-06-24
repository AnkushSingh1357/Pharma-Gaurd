CREATE TABLE evidence_assessments (
    assessment_id VARCHAR(36) PRIMARY KEY,
    claim_id VARCHAR(36) NOT NULL REFERENCES claims(claim_id) ON DELETE CASCADE,
    source_prior_score NUMERIC(5, 4) NOT NULL,
    recency_score NUMERIC(5, 4) NOT NULL,
    approval_score NUMERIC(5, 4) NOT NULL,
    sme_score NUMERIC(5, 4) NOT NULL,
    consistency_score NUMERIC(5, 4) NOT NULL,
    audience_fit_score NUMERIC(5, 4) NOT NULL,
    geography_fit_score NUMERIC(5, 4) NOT NULL,
    penalty_score NUMERIC(5, 4) NOT NULL,
    evidence_score NUMERIC(5, 4) NOT NULL,
    strength_band VARCHAR(16) NOT NULL,
    explanation_json JSON NOT NULL,
    scored_at TIMESTAMPTZ NOT NULL
);

CREATE INDEX ix_evidence_assessments_claim_id ON evidence_assessments(claim_id);
CREATE INDEX ix_evidence_assessments_evidence_score ON evidence_assessments(evidence_score);
CREATE INDEX ix_evidence_assessments_strength_band ON evidence_assessments(strength_band);
