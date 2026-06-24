#!/usr/bin/env bash
# Verify Ollama models + optional Groq key (hybrid LLM). See docs/HYBRID_LLM_SETUP.md.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
exec "$ROOT/scripts/check_llm_setup.sh"
