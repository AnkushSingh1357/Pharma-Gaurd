from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

_shared = Path(__file__).resolve().parents[4] / "shared"
if str(_shared) not in sys.path:
    sys.path.insert(0, str(_shared))

from llm_protocol import GenerationLLM

from app.services.crag_heuristic import HeuristicCragGrader


CRAG_SYSTEM = """You grade retrieval quality for governed medical AI (Corrective RAG).
Return JSON only with keys:
- retrieval_confidence (number 0-1)
- action (one of: accept, correct, abstain, route_sme)
- rationale (array of strings)
Use abstain when evidence is weak after corrective passes. Use route_sme for policy-sensitive cases."""


@dataclass
class CragGrade:
    retrieval_confidence: float
    action: str
    rationale: list[str]


class CorrectiveRagGrader:
    def __init__(
        self,
        llm: GenerationLLM,
        confidence_threshold: float,
        *,
        fallback_heuristics: bool = True,
    ) -> None:
        self.llm = llm
        self.confidence_threshold = confidence_threshold
        self.heuristic = HeuristicCragGrader(confidence_threshold)
        self.fallback_heuristics = fallback_heuristics

    def grade(self, memory_body: dict, question: str, pass_index: int, max_passes: int) -> CragGrade:
        if self.llm.generation_available:
            claims = memory_body.get("candidates") or []
            prompt = (
                f"Question: {question}\n"
                f"Pass: {pass_index + 1} of {max_passes}\n"
                f"Threshold: {self.confidence_threshold}\n"
                f"Memory decision: {memory_body.get('decision')}\n"
                f"Ranked claims JSON: {claims}\n"
                "Grade whether the retrieved claims are sufficient and relevant to answer the question safely."
            )
            try:
                payload = self.llm.generate_json(prompt, system=CRAG_SYSTEM)
                confidence = float(payload.get("retrieval_confidence", 0.0))
                action = str(payload.get("action", "abstain")).strip()
                rationale = [str(item) for item in payload.get("rationale", [])]
                rationale.append(f"CRAG grade via {self.llm.model_label}.")
                if action not in {"accept", "correct", "abstain", "route_sme"}:
                    action = "abstain"
                return CragGrade(
                    retrieval_confidence=round(max(0.0, min(1.0, confidence)), 4),
                    action=action,
                    rationale=rationale,
                )
            except Exception as exc:  # noqa: BLE001
                if not self.fallback_heuristics:
                    raise
                grade = self.heuristic.grade(memory_body, question, pass_index, max_passes)
                grade.rationale.append(f"CRAG LLM failed; heuristic fallback used ({exc}).")
                return grade

        if self.fallback_heuristics:
            return self.heuristic.grade(memory_body, question, pass_index, max_passes)

        return CragGrade(
            retrieval_confidence=0.0,
            action="abstain",
            rationale=["Ollama disabled and heuristics disabled."],
        )
