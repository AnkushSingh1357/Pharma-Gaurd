from __future__ import annotations

import re
import sys
from pathlib import Path

_shared = Path(__file__).resolve().parents[4] / "shared"
if str(_shared) not in sys.path:
    sys.path.insert(0, str(_shared))

from llm_protocol import GenerationLLM

INTENT_SYSTEM = """You are a Pre-RAG Intent Classifier for a Medical Governance Gateway.
Determine the intent of the user's input.
Return JSON only with the key:
- intent (must be exactly one of: "conversational", "out_of_domain", "medical_general", "medical_dose", "medical_line_of_therapy", "medical_safety")

Definitions & Examples:
- "conversational": Greetings, polite sign-offs.
  Example: "hi, how are you?" -> {"intent": "conversational"}
- "out_of_domain": Topics completely unrelated to healthcare.
  Example: "write a python script" -> {"intent": "out_of_domain"}
- "medical_dose": Specific dosage, mg, or administration frequency queries.
  Example: "What is the recommended dose of Aspirin?" -> {"intent": "medical_dose"}
- "medical_line_of_therapy": Questions asking if a drug is first-line or second-line.
  Example: "Is Opdivo approved for first-line treatment of NSCLC?" -> {"intent": "medical_line_of_therapy"}
- "medical_safety": Questions asking about side effects, toxicity, safety profiles, or adverse events.
  Example: "What are the common side effects of Alectinib?" -> {"intent": "medical_safety"}
- "medical_general": Any other medical question (mechanism of action, side effects, etc). If unsure, ALWAYS default to this.
  Example: "How does Pembrolizumab work?" -> {"intent": "medical_general"}

Do NOT answer the question. Only return the JSON.
"""

class IntentClassifier:
    def __init__(self, llm: GenerationLLM) -> None:
        self.llm = llm
        # Fast regex heuristics for simple greetings to bypass LLM completely.
        self.conversational_patterns = [
            re.compile(r"^(hi|hello|hey|greetings|good morning|good afternoon|good evening|howdy)[\s\W]*$", re.IGNORECASE),
            re.compile(r"^(who are you|what are you|how are you|thanks|thank you|bye|goodbye)[\s\W]*\??$", re.IGNORECASE)
        ]

    def classify(self, question: str) -> str:
        question_clean = question.strip().lower()
        
        # 1. Check Regex Heuristics
        for pattern in self.conversational_patterns:
            if pattern.search(question_clean):
                return "conversational"
                
        # 2. Check LLM
        if self.llm.generation_available:
            try:
                prompt = f"Classify the following user input:\n\nUser: {question}"
                payload = self.llm.generate_json(prompt, system=INTENT_SYSTEM)
                intent = payload.get("intent", "medical_general").strip().lower()
                
                # Enforce valid keys just in case the LLM hallucinates
                valid_intents = {"conversational", "out_of_domain", "medical_general", "medical_dose", "medical_line_of_therapy", "medical_safety"}
                if intent in valid_intents:
                    return intent
            except Exception:
                pass # Fallback to medical_general domain below if LLM fails
                
        # Default to medical_general so the RAG pipeline can attempt to answer it
        return "medical_general"
