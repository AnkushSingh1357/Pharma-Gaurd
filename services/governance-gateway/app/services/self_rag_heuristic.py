from __future__ import annotations

import re
from dataclasses import dataclass


INTENT_EXPANSIONS = {
    "dose": ["approved dose", "dose adjustment", "posology"],
    "line_of_therapy": ["first-line", "approved indication", "line of therapy"],
    "safety": ["warnings", "precautions", "adverse events"],
    "biomarker": ["biomarker testing", "egfr"],
    "general": ["approved scientific source"],
}


@dataclass
class RefinedQuery:
    original_question: str
    refined_question: str
    intent: str
    rationale: list[str]


class HeuristicSelfRagRefiner:
    def classify_intent(self, question: str) -> str:
        lowered = question.lower()
        if any(term in lowered for term in ["dose", "dosing", "mg", "administration"]):
            return "dose"
        if any(term in lowered for term in ["first-line", "indication", "approved use", "boundary"]):
            return "line_of_therapy"
        if any(term in lowered for term in ["risk", "warning", "toxicity", "safety", "ild"]):
            return "safety"
        if any(term in lowered for term in ["biomarker", "egfr", "mutation"]):
            return "biomarker"
        return "general"

    def refine(self, question: str, pass_index: int) -> RefinedQuery:
        intent = self.classify_intent(question)
        rationale = [f"Intent classified as {intent}."]
        tokens = [token for token in re.findall(r"[a-zA-Z0-9]+", question.lower()) if len(token) > 2]
        if len(tokens) >= 6 and pass_index == 0:
            return RefinedQuery(
                original_question=question,
                refined_question=question,
                intent=intent,
                rationale=rationale + ["Question already specific enough for first pass."],
            )
        expansions = INTENT_EXPANSIONS[intent]
        if pass_index == 0:
            refined = f"{question} {' '.join(expansions[:2])}"
            rationale.append("Added intent-specific retrieval terms (heuristic Self-RAG pass 1).")
        else:
            refined = f"{question} {' '.join(expansions)} evidence-approved"
            rationale.append("Broadened retrieval terms for corrective pass (heuristic Self-RAG pass 2).")
        return RefinedQuery(
            original_question=question,
            refined_question=refined.strip(),
            intent=intent,
            rationale=rationale,
        )
