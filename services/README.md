# Services Overview

This repository currently contains service-local development scaffolds under:

- `services/ingestion-service`
- `services/chunking-service`
- `services/scoring-service`
- `services/graph-service`
- `services/retrieval-service`
- `services/memory-api`
- `services/governance-gateway`
- `shared/ollama_client` (Ollama HTTP client used by gateway, retrieval, chunking)

## Important migration rule

The canonical shared database lineage is now the repo-level Alembic setup in:

- [`database/`](/Users/mobcoderid-296/Desktop/AS-Application/database)

Interpretation:

- service-local `alembic.ini` files are useful for isolated service development
- shared PostgreSQL schema truth should be treated as repo-level, not service-local
- new cross-service schema changes should land in the repo-level lineage first

## Current practical workflow

1. update shared SQL snapshots in [`schemas/`](/Users/mobcoderid-296/Desktop/AS-Application/schemas)
2. update repo-level migration logic in [`database/alembic/versions/`](/Users/mobcoderid-296/Desktop/AS-Application/database/alembic/versions)
3. apply or test the baseline with `python3 -m alembic upgrade head` from [`database/`](/Users/mobcoderid-296/Desktop/AS-Application/database)
4. keep service-local scaffolds aligned, but do not treat them as the long-term schema authority

## Postgres dev fixtures vs ingest

Integration tests expect **stable** chunk IDs on `*-RET-*` / `*-TEST-*` sources.
If ingest was run on the default manifest by mistake:

```bash
python3 scripts/restore_postgres_fixtures.py
```

## Your 10,000 eval samples (loaded in Postgres)

All rows from `output/*.csv` are in the **`eval_cases`** table (10,000 rows):

| Dataset | Rows |
|---------|------|
| golden | 2,500 |
| adversarial | 2,500 |
| governance | 2,000 |
| retrieval | 1,500 |
| sme | 1,500 |

```bash
python3 scripts/load_eval_pack_to_db.py          # load / refresh 10K
python3 scripts/load_eval_pack_to_db.py --verify-only

# Run evaluators (CSV or DB — same data; start gateway first)
LIMIT=100 ./scripts/run_full_eval_pack.sh      # sample
./scripts/run_full_eval_pack.sh                # full 10K suite (slow)
```

These are **test questions**, not source PDFs. The knowledge base (chunks/embeddings)
is separate and backs retrieval; the 10K drives benchmarks.

## Eval-pack knowledge corpus (14 sources)

Build the corpus aligned with `generate_nsclc_eval_pack.py` (does not touch
`*-RET-*` / `*-TEST-*` fixtures):

```bash
./scripts/check_ollama.sh
python3 scripts/setup_eval_corpus.py          # register + chunk + embed
python3 scripts/setup_eval_corpus.py --no-embed   # faster, chunks only
```

Outputs live under `data/eval_corpus/`. Expect ~55+ chunks and embeddings for the
14 catalog sources, plus 5 unchanged fixture chunks.

Seed claims + evidence assessments (so `/gateway/answer` ranks eval sources):

```bash
python3 scripts/seed_eval_claims.py
python3 scripts/seed_eval_graph_entities.py   # molecules, diseases, study/risk links
```

Graph queries (same Postgres DB):

```bash
cd services/graph-service && uvicorn app.main:app --port 8082
curl "http://127.0.0.1:8082/graph/claims/clm-eval-druga-dose/neighborhood?depth=2"
```

## Ingest pipeline (custom manifests)

`scripts/run_ingest_pipeline.py` chunks raw text and optionally embeds via Ollama.
It **refuses** protected integration-test source IDs unless `--force-fixtures`.

The 10K rows in `output/*.csv` are an **eval harness** (questions), not documents
to ingest. Run eval with `eval/runners/run_golden_memory_eval.py`. See `output/summary.md`.
