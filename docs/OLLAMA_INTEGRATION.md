# Ollama Integration

This repository uses local [Ollama](https://ollama.com) models:

| Role | Model tag |
|------|-----------|
| Embeddings | `qwen3-embedding:8b` |
| Self-RAG, CRAG (routing) | `phi3.5:latest` (Ollama) |
| Answer synthesis | `llama-3.3-70b-versatile` (Groq) → `qwen3.5:9b` (Ollama fallback) |

See [HYBRID_LLM_SETUP.md](./HYBRID_LLM_SETUP.md) for full `.env` and Groq key setup.

## Setup

```bash
ollama pull qwen3-embedding:8b
ollama pull phi3.5:latest
ollama pull qwen3.5:9b
ollama serve
./scripts/check_llm_setup.sh
```

Copy `.env.example` to `.env` and adjust URLs if needed.

## Where models are used

| Service | Embedding model | Generation model |
|---------|-----------------|------------------|
| `governance-gateway` | configured (future query embed) | Self-RAG, CRAG, synthesizer |
| `retrieval-service` | query embedding + cosine rerank | — |
| `chunking-service` | `POST /chunking/embed` | — |

## Fallback behavior

If Ollama is unreachable and `GW_OLLAMA_FALLBACK_HEURISTICS=true` (default), the gateway uses deterministic Self-RAG/CRAG logic and returns evidence snippets verbatim instead of synthesized prose.

## Health check

```bash
curl http://localhost:11434/api/tags
```

## Example: embed chunks

```bash
curl -X POST http://localhost:8002/chunking/embed \
  -H 'Content-Type: application/json' \
  -d '{"texts":["The recommended dose is 80 mg once daily."]}'
```

## Example: governed answer

```bash
curl -X POST http://localhost:8080/gateway/answer \
  -H 'Content-Type: application/json' \
  -d '{
    "question": "What is the approved dose for DRUG-A in NSCLC?",
    "user_role": "Medical_Information_Specialist",
    "audience": "HCP",
    "geography": "EU / EMA",
    "therapy_area": "NSCLC"
  }'
```

Response includes `embedding_model` and `generation_model` fields documenting which Ollama tags were configured.
