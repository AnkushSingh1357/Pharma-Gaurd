-- Governed gateway responses (live / manual queries). Not eval benchmark cases.
CREATE TABLE gateway_answers (
    answer_id VARCHAR(36) PRIMARY KEY,
    request_id VARCHAR(36) NOT NULL,
    question TEXT NOT NULL,
    user_role VARCHAR(128),
    audience VARCHAR(64),
    geography TEXT,
    therapy_area TEXT,
    policy_profile VARCHAR(64),
    decision VARCHAR(64) NOT NULL,
    policy_outcome VARCHAR(128) NOT NULL,
    retrieval_confidence DOUBLE PRECISION,
    citation_validation_passed BOOLEAN NOT NULL DEFAULT FALSE,
    embedding_model VARCHAR(128),
    generation_model VARCHAR(128),
    response_json JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX ix_gateway_answers_decision ON gateway_answers(decision);
CREATE INDEX ix_gateway_answers_created_at ON gateway_answers(created_at DESC);
CREATE INDEX ix_gateway_answers_request_id ON gateway_answers(request_id);
