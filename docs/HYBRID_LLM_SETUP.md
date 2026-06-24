# Hybrid LLM setup (Groq + Ollama)

The governance gateway uses **different models per step** so M5 16GB stays responsive:

| Step | Backend | Default model |
|------|---------|----------------|
| **Embeddings** (search) | Ollama | `qwen3-embedding:8b` |
| **Self-RAG** (refine question) | Ollama | `llama3.1:8b` |
| **CRAG** (grade retrieval) | Heuristic | N/A |
| **Answer synthesis** | **Groq** → Ollama fallback | `llama-3.3-70b-versatile` → `qwen3.5:9b` |

## `.env` (repo root)

```bash
# Groq — primary synthesis
GROQ_API_KEY=gsk_...
GW_GROQ_ENABLED=true
GW_GROQ_MODEL=llama-3.3-70b-versatile

# Ollama
GW_OLLAMA_BASE_URL=http://127.0.0.1:11434
GW_OLLAMA_EMBEDDING_MODEL=qwen3-embedding:8b
GW_OLLAMA_ROUTING_MODEL=llama3.1:8b
GW_OLLAMA_SYNTHESIS_FALLBACK_MODEL=qwen3.5:9b
GW_ROUTING_TIMEOUT_SECONDS=45
```

## Pull Ollama models

```bash
ollama pull phi3.5:latest
ollama pull qwen3-embedding:8b
ollama pull qwen3.5:9b    # synthesis fallback (or qwen3.5:4b on 16GB Mac)
```

## Verify

```bash
./scripts/check_llm_setup.sh
```

## Run gateway

```bash
./scripts/run_gateway.sh
```

Response JSON will show e.g. `"generation_model": "groq:llama-3.3-70b-versatile"` and explanations mentioning `phi3.5` for Self-RAG/CRAG.
