CREATE VIEW latest_evidence_assessments AS
SELECT ea.*
FROM evidence_assessments ea
JOIN (
    SELECT claim_id, MAX(scored_at) AS max_scored_at
    FROM evidence_assessments
    GROUP BY claim_id
) latest
  ON latest.claim_id = ea.claim_id
 AND latest.max_scored_at = ea.scored_at;
