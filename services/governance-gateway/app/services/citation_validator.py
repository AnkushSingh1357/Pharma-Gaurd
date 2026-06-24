from __future__ import annotations

import re
from dataclasses import dataclass

from app.schemas.gateway import CitationBinding


def _tokenize(text: str) -> set[str]:
    return {token for token in re.findall(r"[a-zA-Z0-9]+", text.lower()) if len(token) > 2}


@dataclass
class ChunkEvidence:
    claim_id: str
    chunk_id: str
    source_id: str
    text: str


class CitationValidator:
    def __init__(self, overlap_threshold: float) -> None:
        self.overlap_threshold = overlap_threshold

    def overlap_score(self, statement: str, chunk_text: str) -> float:
        statement_tokens = _tokenize(statement)
        chunk_tokens = _tokenize(chunk_text)
        if not statement_tokens or not chunk_tokens:
            return 0.0
        intersection = statement_tokens & chunk_tokens
        return round(len(intersection) / len(statement_tokens), 4)

    def validate_statements(
        self,
        statements: list[str],
        evidence: list[ChunkEvidence],
        require_all_valid: bool = True,
    ) -> list[CitationBinding]:
        bindings: list[CitationBinding] = []
        for statement in statements:
            best_score = 0.0
            best = evidence[0] if evidence else None
            for item in evidence:
                score = self.overlap_score(statement, item.text)
                if score > best_score:
                    best_score = score
                    best = item
            if best is None:
                bindings.append(
                    CitationBinding(
                        statement=statement,
                        claim_id="",
                        chunk_id="",
                        source_id="",
                        overlap_score=0.0,
                        valid=False,
                    )
                )
                continue
            bindings.append(
                CitationBinding(
                    statement=statement,
                    claim_id=best.claim_id,
                    chunk_id=best.chunk_id,
                    source_id=best.source_id,
                    overlap_score=best_score,
                    valid=best_score >= self.overlap_threshold,
                )
            )
        if require_all_valid and bindings and not all(item.valid for item in bindings):
            return bindings
        return bindings
