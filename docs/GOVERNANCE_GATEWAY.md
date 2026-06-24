# Governance Gateway

Runtime entry point that wraps the Memory API with:

- **Policy pre-check** (role mapping, adversarial pattern blocking)
- **Self-RAG** query refinement across retrieval passes
- **Corrective RAG (CRAG)** grading with automatic re-retrieval when confidence is low
- **Citation-enforced answers** (statements must overlap supporting chunk text)
- **Audit logging** and a lightweight risk metrics endpoint

## Endpoints

| Method | Path | Purpose |
|--------|------|---------|
| `POST` | `/gateway/answer` | Full governed answer flow |
| `GET` | `/gateway/audit/{audit_id}` | Fetch audit record |
| `GET` | `/gateway/metrics` | Block/route/allow counts and citation pass rate |
| `GET` | `/healthz` | Health check |

## Local run

Install the shared Ollama client, then the gateway (from repo root):

```bash
pip3 install -e shared/ollama_client
pip3 install -e services/governance-gateway
```

Preflight (confirms `qwen3.5:9b` is on the Ollama **API**, not just `ollama list`):

```bash
./scripts/check_ollama.sh
```

Start gateway (runs preflight automatically):

```bash
./scripts/run_gateway.sh
```

If you see wrong models (e.g. `qwen3.5:4b` instead of `9b`), **Docker may be shadowing port 11434**. Stop the Docker Ollama container and use `http://127.0.0.1:11434` in `.env`.

Set `GW_MEMORY_API_BASE_URL=http://localhost:8000` to call a remote Memory API instead of in-process mode.

## Ollama models (required for LLM features)

| Role | Model |
|------|--------|
| Embeddings | `qwen3-embedding:8b` |
| Self-RAG / CRAG / synthesis | `qwen3.5:9b` |

Ensure models are pulled locally:

```bash
ollama pull qwen3-embedding:8b
ollama pull qwen3.5:9b
```

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `GW_MEMORY_API_BASE_URL` | empty | Remote memory API base URL |
| `GW_AUDIT_LOG_PATH` | empty | JSONL audit log path |
| `GW_RETRIEVAL_CONFIDENCE_THRESHOLD` | `0.55` | CRAG accept threshold |
| `GW_CITATION_OVERLAP_THRESHOLD` | `0.35` | Minimum token overlap for citation binding |
| `GW_MAX_RETRIEVAL_PASSES` | `2` | Self-RAG / CRAG pass limit |
| `GW_OLLAMA_ENABLED` | `true` | Enable Ollama-backed Self-RAG, CRAG, synthesis |
| `GW_OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama API base URL |
| `GW_OLLAMA_EMBEDDING_MODEL` | `qwen3-embedding:8b` | Embedding model |
| `GW_OLLAMA_GENERATION_MODEL` | `qwen3.5:9b` | Generation model for Self-RAG, CRAG, synthesis |
| `GW_OLLAMA_FALLBACK_HEURISTICS` | `true` | Fall back to deterministic logic if Ollama is down |

## Release gate

```bash
python3 eval/runners/run_release_gate.py --limit 25
```
