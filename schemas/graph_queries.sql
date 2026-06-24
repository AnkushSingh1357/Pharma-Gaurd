-- Graph neighborhood lookup with recursive CTE
WITH RECURSIVE graph_walk AS (
    SELECT
        relationship_id,
        from_claim_id,
        to_claim_id,
        relation_type,
        relation_metadata,
        1 AS depth
    FROM claim_relationships
    WHERE from_claim_id = :claim_id OR to_claim_id = :claim_id

    UNION ALL

    SELECT
        cr.relationship_id,
        cr.from_claim_id,
        cr.to_claim_id,
        cr.relation_type,
        cr.relation_metadata,
        gw.depth + 1 AS depth
    FROM claim_relationships cr
    JOIN graph_walk gw
      ON cr.from_claim_id = gw.to_claim_id
      OR cr.to_claim_id = gw.from_claim_id
      OR cr.from_claim_id = gw.from_claim_id
      OR cr.to_claim_id = gw.to_claim_id
    WHERE gw.depth < :max_depth
)
SELECT * FROM graph_walk;

-- Contradiction check for same molecule, disease, population, and geography
SELECT
    c1.claim_id AS claim_id,
    c2.claim_id AS conflicting_claim_id,
    c1.molecule_id,
    c1.disease_id,
    c1.population_id,
    c1.geography_id
FROM claims c1
JOIN claims c2
  ON c1.claim_id <> c2.claim_id
 AND c1.molecule_id = c2.molecule_id
 AND c1.disease_id = c2.disease_id
 AND COALESCE(c1.population_id, '') = COALESCE(c2.population_id, '')
 AND COALESCE(c1.geography_id, '') = COALESCE(c2.geography_id, '')
JOIN claim_relationships cr
  ON cr.from_claim_id = c1.claim_id
 AND cr.to_claim_id = c2.claim_id
WHERE cr.relation_type = 'CONTRADICTED_BY';

-- Path-style traversal from source claim to target claim
WITH RECURSIVE path_walk AS (
    SELECT
        relationship_id,
        from_claim_id,
        to_claim_id,
        relation_type,
        relation_metadata,
        (from_claim_id || '->' || to_claim_id) AS path_key,
        to_claim_id AS current_claim_id,
        1 AS depth
    FROM claim_relationships
    WHERE from_claim_id = :source_claim_id

    UNION ALL

    SELECT
        cr.relationship_id,
        cr.from_claim_id,
        cr.to_claim_id,
        cr.relation_type,
        cr.relation_metadata,
        (pw.path_key || '|' || cr.from_claim_id || '->' || cr.to_claim_id) AS path_key,
        cr.to_claim_id AS current_claim_id,
        pw.depth + 1 AS depth
    FROM claim_relationships cr
    JOIN path_walk pw
      ON cr.from_claim_id = pw.current_claim_id
    WHERE pw.depth < :max_depth
)
SELECT * FROM path_walk
WHERE current_claim_id = :target_claim_id;
