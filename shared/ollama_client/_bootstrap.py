"""Add repo ``shared/`` to sys.path so ``ollama_client`` imports work without pip install."""

from __future__ import annotations

import sys
from pathlib import Path


def ensure_ollama_client_path() -> None:
    shared_root = Path(__file__).resolve().parent.parent
    shared_str = str(shared_root)
    if shared_str not in sys.path:
        sys.path.insert(0, shared_str)
