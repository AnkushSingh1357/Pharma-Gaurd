-- PostgreSQL lexical search example using full-text search
SELECT
    c.chunk_id,
    ts_rank(
        to_tsvector('english', c.text),
        plainto_tsquery('english', :question)
    ) AS lexical_score
FROM chunks c
ORDER BY lexical_score DESC;
