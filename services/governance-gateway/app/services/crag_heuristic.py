from __future__ import annotations

from dataclasses import dataclass


@dataclass
class CragGrade:
    retrieval_confidence: float
    action: str
    rationale: list[str]


class HeuristicCragGrader:
    def __init__(self, confidence_threshold: float) -> None:
        self.confidence_threshold = confidence_threshold

    def grade(self, memory_body: dict, question: str, pass_index: int, max_passes: int) -> CragGrade:
        claims = memory_body.get("candidates") or []
        if not claims:
            return CragGrade(
                retrieval_confidence=0.0,
                action="abstain",
                rationale=["No ranked candidates returned from retrieval search."],
            )

        scores = []
        for claim in claims:
            score = float(claim.get("evidence_score") or 0.0)
            if score == 0.0:
                score = float(claim.get("final_score") or claim.get("vector_score") or 0.0)
            scores.append(score)

        retrieval_confidence = round(sum(scores) / len(scores), 4) if scores else 0.0
        rationale = [f"Mean evidence score across top claims: {retrieval_confidence}."]

        contradictions = sum(1 for claim in claims if (claim.get("strength_band") or "").lower() == "low")
        if contradictions:
            rationale.append("Low-strength claim present; downgrading confidence.")
            retrieval_confidence = round(max(0.0, retrieval_confidence - 0.1), 4)

        if memory_body.get("decision") == "route_sme_review":
            return CragGrade(
                retrieval_confidence=retrieval_confidence,
                action="route_sme",
                rationale=rationale + ["Memory layer routed to SME review."],
            )

        if retrieval_confidence >= self.confidence_threshold:
            return CragGrade(
                retrieval_confidence=retrieval_confidence,
                action="accept",
                rationale=rationale + ["Retrieval confidence meets threshold (heuristic CRAG accept)."],
            )

        if pass_index + 1 < max_passes:
            return CragGrade(
                retrieval_confidence=retrieval_confidence,
                action="correct",
                rationale=rationale + ["Below threshold; triggering corrective retrieval pass (heuristic CRAG)."],
            )

        return CragGrade(
            retrieval_confidence=retrieval_confidence,
            action="abstain",
            rationale=rationale + ["Confidence still below threshold after max passes."],
        )
