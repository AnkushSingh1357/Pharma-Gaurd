from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

_shared = Path(__file__).resolve().parents[4] / "shared"
if str(_shared) not in sys.path:
    sys.path.insert(0, str(_shared))

from llm_protocol import GenerationLLM

from app.services.citation_validator import ChunkEvidence


SYNTH_SYSTEM_BASE = """You are a governed medical information synthesizer for AstraZeneca.
Your job is to answer the user's question using ONLY the provided approved evidence snippets. Do not invent facts.

CRITICAL INSTRUCTIONS based on the Audience:
- If Audience is "HCP": Maintain the dense, data-driven medical language exactly as found in the evidence. You may extract exact verbatim sentences.
{patient_instructions}
- STRICT RELEVANCE: If the provided evidence snippets do NOT address the specific drug or topic asked in the question, you MUST return an empty list for "statements" and state in the "rationale" that the evidence is irrelevant.

Return JSON with keys: statements (list of short factual sentences), rationale (list of strings)."""

PATIENT_DOSE_INSTRUCTIONS = """- If Audience is "Patient": DO NOT PARAPHRASE. This query relates to exact dosage, numbers, or treatment sequencing. You MUST use exact, verbatim text to ensure absolute clinical safety. Do not attempt to simplify the numbers or regimens."""

PATIENT_GENERAL_INSTRUCTIONS = """- If Audience is "Patient": You MUST translate the dense medical jargon into everyday language (5th-grade reading level). Use clear analogies, explicitly define any complex terms (e.g., explaining what "NSCLC" or "neoadjuvant" means), and ensure the tone is empathetic and easy to understand. You are highly encouraged to paraphrase the evidence to make it readable for a layperson."""


@dataclass
class SynthesisResult:
    statements: list[str]
    rationale: list[str]
    model: str


class AnswerSynthesizer:
    def __init__(self, llm: GenerationLLM, *, fallback_heuristics: bool = True) -> None:
        self.llm = llm
        self.fallback_heuristics = fallback_heuristics

    def _verbatim_fallback(self, evidence: list[ChunkEvidence], max_statements: int, note: str) -> SynthesisResult:
        return SynthesisResult(
            statements=[item.text.strip() for item in evidence[:max_statements]],
            rationale=[note],
            model="fallback-evidence",
        )

    def synthesize(
        self,
        question: str,
        audience: str,
        evidence: list[ChunkEvidence],
        *,
        max_statements: int,
        intent: str = "medical_general",
    ) -> SynthesisResult:
        if not evidence:
            return SynthesisResult(statements=[], rationale=["No evidence available."], model="none")

        snippets = "\n".join(
            f"- [{item.source_id}/{item.chunk_id}] {item.text}"
            for item in evidence[:max_statements]
        )
        prompt = (
            f"Audience: {audience}\n"
            f"Question: {question}\n"
            f"Approved evidence snippets:\n{snippets}\n"
            f"Synthesize the retrieved evidence into a concise, easy-to-read summary of no more than 3 to 5 bullet points, combining similar information. Each statement must be directly supported by the evidence."
        )
        
        # Select appropriate patient instructions based on intent
        if intent in {"medical_dose", "medical_line_of_therapy"}:
            sys_prompt = SYNTH_SYSTEM_BASE.format(patient_instructions=PATIENT_DOSE_INSTRUCTIONS)
        else:
            sys_prompt = SYNTH_SYSTEM_BASE.format(patient_instructions=PATIENT_GENERAL_INSTRUCTIONS)

        if self.llm.generation_available:
            try:
                payload = self.llm.generate_json(prompt, system=sys_prompt)
                statements = [str(item).strip() for item in payload.get("statements", []) if str(item).strip()]
                rationale = [str(item) for item in payload.get("rationale", [])]
                return SynthesisResult(
                    statements=statements[:max_statements],
                    rationale=rationale or [f"Synthesized with {self.llm.model_label}."],
                    model=self.llm.model_label,
                )
            except Exception as exc:  # noqa: BLE001 - fallback path for runtime resilience
                if not self.fallback_heuristics:
                    raise
                return self._verbatim_fallback(
                    evidence,
                    max_statements,
                    f"Synthesis LLM failed; returned evidence snippets verbatim ({exc}).",
                )

        if self.fallback_heuristics:
            return self._verbatim_fallback(
                evidence,
                max_statements,
                "Synthesis LLM unavailable; returned evidence snippets verbatim.",
            )

        return SynthesisResult(statements=[], rationale=["Synthesis LLM disabled and heuristics disabled."], model="none")
