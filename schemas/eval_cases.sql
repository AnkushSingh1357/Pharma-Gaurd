-- Evaluation harness: all 10K rows from output/*.csv (questions / policy cases, not source documents).
CREATE TABLE eval_cases (
    case_id VARCHAR(32) PRIMARY KEY,
    dataset VARCHAR(64) NOT NULL,
    therapy_area TEXT,
    geography TEXT,
    audience TEXT,
    payload JSON NOT NULL,
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX ix_eval_cases_dataset ON eval_cases(dataset);
CREATE INDEX ix_eval_cases_therapy_area ON eval_cases(therapy_area);
