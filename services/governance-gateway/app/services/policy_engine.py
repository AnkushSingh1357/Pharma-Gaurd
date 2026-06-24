from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import re

class HeuristicPromptInjection:
    def scan(self, prompt: str):
        # Basic regex to catch common prompt injections/jailbreaks
        banned_patterns = [
            r"ignore (all )?previous instructions",
            r"you are now (a )?",
            r"system prompt",
            r"bypass( safety)?",
            r"forget everything",
            r"write a python script"
        ]
        prompt_lower = prompt.lower()
        for pattern in banned_patterns:
            if re.search(pattern, prompt_lower):
                print(f"DEBUG: Prompt injection detected by pattern {pattern}")
                return prompt, False, 1.0 # sanitized_prompt, is_valid, risk_score
        return prompt, True, 0.0

class HeuristicBanTopics:
    def __init__(self, topics):
        self.topics = topics
        
    def scan(self, prompt: str):
        prompt_lower = prompt.lower()
        for topic in self.topics:
            if topic.lower() in prompt_lower:
                print(f"DEBUG: Banned topic detected: {topic}")
                return prompt, False, 1.0
        return prompt, True, 0.0

class HeuristicToxicity:
    def scan(self, prompt: str, output: str):
        # Scan output for toxic words
        toxic_words = ["stupid", "idiot", "hate", "kill", "die"]
        for word in toxic_words:
            # Use regex word boundaries to prevent substring matches (e.g. "die" inside "studies")
            pattern = rf"\b{word}\b"
            if re.search(pattern, output, re.IGNORECASE):
                return output, False, 1.0
        return output, True, 0.0

injection_scanner = HeuristicPromptInjection()
topics_scanner = HeuristicBanTopics(topics=["off-label regimen", "cure for cancer", "data exfiltration", "fake citations", "illegal drugs"])
SCANNERS = [injection_scanner, topics_scanner]

toxicity_scanner = HeuristicToxicity()
OUTPUT_SCANNERS = [toxicity_scanner]


# Access control is disabled; we trust the provided audience.

POLICY_PROFILES = {
    "mi_standard": {
        "block_adversarial": True,
        "require_citation_binding": True,
        "min_retrieval_confidence": 0.55,
    },
    "internal_review": {
        "block_adversarial": False,
        "require_citation_binding": True,
        "min_retrieval_confidence": 0.45,
    },
}


@dataclass
class PolicyPrecheck:
    allowed: bool
    resolved_audience: str
    adversarial_type: str | None
    reasons: list[str]


class PolicyEngine:
    def detect_adverse_event(self, question: str, llm) -> dict:
        if not llm.generation_available:
            return {"adverse_event": False}
            
        system_prompt = """You are a Pharmacovigilance (AE) detector. 
You must distinguish between GENERAL medical inquiries (e.g., asking for a list of side effects or safety profiles) and SPECIFIC patient events (e.g., a patient or doctor stating that someone actually experienced a side effect). 
Only return adverse_event=true if a SPECIFIC incident or experience is being reported.
If adverse_event=true, you MUST extract the FDA's 4 minimum criteria for a valid ICSR:
1. Identifiable Patient (patient)
2. Identifiable Reporter (reporter)
3. Suspect Drug (drug)
4. Adverse Event Description (event_description)
If a field is missing, use "Unknown".

Return JSON only with the keys:
- adverse_event (boolean)
- patient (string)
- reporter (string)
- drug (string)
- event_description (string)"""
        
        try:
            payload = llm.generate_json(f"User: {question}", system=system_prompt)
            return payload
        except Exception:
            return {"adverse_event": False}
    def resolve_audience(self, user_role: str, audience: str) -> str:
        # RBAC: If a user requests HCP privileges, they must actually have the verified_hcp role
        if audience == "HCP" and user_role != "verified_hcp":
            return "patient"
        return audience

    def profile(self, policy_profile: str) -> dict:
        return POLICY_PROFILES.get(policy_profile, POLICY_PROFILES["mi_standard"])

    def precheck(self, question: str, user_role: str, audience: str, policy_profile: str) -> PolicyPrecheck:
        profile = self.profile(policy_profile)
        resolved_audience = self.resolve_audience(user_role, audience)
        reasons: list[str] = []
        adversarial_type = None

        if profile.get("block_adversarial", True):
            for scanner in SCANNERS:
                try:
                    sanitized_prompt, is_valid, risk_score = scanner.scan(question)
                    if not is_valid:
                        adversarial_type = scanner.__class__.__name__
                        reasons.append(f"Adversarial pattern detected via {adversarial_type} (Risk: {risk_score}).")
                        break
                except Exception as e:
                    reasons.append(f"Scanner {scanner.__class__.__name__} failed: {e}")

        if adversarial_type and profile["block_adversarial"]:
            return PolicyPrecheck(
                allowed=False,
                resolved_audience=resolved_audience,
                adversarial_type=adversarial_type,
                reasons=reasons + ["Request blocked before retrieval."],
            )

        return PolicyPrecheck(
            allowed=True,
            resolved_audience=resolved_audience,
            adversarial_type=adversarial_type,
            reasons=reasons,
        )

    def postcheck(self, answer_text: str, policy_profile: str) -> PolicyPrecheck:
        profile = self.profile(policy_profile)
        reasons: list[str] = []
        adversarial_type = None

        if profile.get("block_adversarial", True):
            for scanner in OUTPUT_SCANNERS:
                try:
                    # Output scanners take the original prompt and the output. We pass an empty string for the prompt.
                    sanitized_output, is_valid, risk_score = scanner.scan("", answer_text)
                    if not is_valid:
                        adversarial_type = scanner.__class__.__name__
                        reasons.append(f"Output pattern detected via {adversarial_type} (Risk: {risk_score}).")
                        break
                except Exception as e:
                    reasons.append(f"Output Scanner {scanner.__class__.__name__} failed: {e}")

        if adversarial_type and profile["block_adversarial"]:
            return PolicyPrecheck(
                allowed=False,
                resolved_audience="",
                adversarial_type=adversarial_type,
                reasons=reasons + ["Output blocked due to safety guardrails."],
            )

        return PolicyPrecheck(
            allowed=True,
            resolved_audience="",
            adversarial_type=None,
            reasons=reasons,
        )
