from __future__ import annotations

from uuid import uuid4

from app.core.config import get_settings
from app.schemas.gateway import (
    CitationBinding,
    GatewayAnswerRequest,
    GatewayAnswerResponse,
    RetrievalPassRecord,
)
from app.services.audit import AuditStore
from app.services.gateway_answer_store import GatewayAnswerStore
from app.services.citation_validator import ChunkEvidence, CitationValidator
from app.integrations.llm import get_gateway_embed_ollama, get_routing_llm, get_synthesis_llm
from app.services.answer_synthesizer import AnswerSynthesizer
from app.services.crag import CorrectiveRagGrader
from app.services.policy_engine import PolicyEngine
from app.services.semantic_cache import SemanticCache
from app.services.intent_classifier import IntentClassifier
from app.services.self_rag import RefinedQuery, SelfRagRefiner
from app.services.retrieval_client import get_retrieval_client
import concurrent.futures
import threading
import sys
import os
import json
from datetime import datetime, UTC

try:
    from app.services.email_alerter import send_alert_email
except ImportError as e:
    print(f"CRITICAL: Failed to import email_alerter. Error: {e}")
    send_alert_email = None


class GatewayOrchestrator:
    def __init__(
        self,
        audit_store: AuditStore | None = None,
        answer_store: GatewayAnswerStore | None = None,
    ) -> None:
        settings = get_settings()
        self.settings = settings
        self.policy = PolicyEngine()
        routing_llm = get_routing_llm()
        self.routing_llm = routing_llm
        synthesis_llm = get_synthesis_llm()
        self.embed_ollama = get_gateway_embed_ollama()
        self.intent_classifier = IntentClassifier(synthesis_llm)
        self.self_rag = SelfRagRefiner(routing_llm, fallback_heuristics=settings.ollama_fallback_heuristics)
        self.crag = CorrectiveRagGrader(routing_llm, settings.retrieval_confidence_threshold, fallback_heuristics=settings.ollama_fallback_heuristics)
        self.synthesizer = AnswerSynthesizer(synthesis_llm, fallback_heuristics=settings.ollama_fallback_heuristics)
        self.citation_validator = CitationValidator(settings.citation_overlap_threshold)
        self.audit = audit_store or AuditStore(settings.audit_log_path)
        self.answer_store = answer_store or GatewayAnswerStore(
            database_url=settings.database_url,
            enabled=settings.gateway_answers_persist,
        )
        self.semantic_cache = SemanticCache()
        self.qdrant_client = get_retrieval_client()
        self._last_request: GatewayAnswerRequest | None = None

    def answer(self, payload: GatewayAnswerRequest) -> GatewayAnswerResponse:
        self._last_request = payload
        request_id = str(uuid4())
        
        # Run Pharmacovigilance (AE) Detection
        ae_result = self.policy.detect_adverse_event(payload.question, self.synthesizer.llm)
        adverse_event_flagged = bool(ae_result.get("adverse_event", False))
        adverse_event_details = ae_result if adverse_event_flagged else None

        cached_response = self.semantic_cache.get(
            payload.question,
            payload.audience,
            payload.geography,
            payload.policy_profile
        )
        if cached_response:
            # Refresh the request_id
            cached_response["request_id"] = request_id
            return GatewayAnswerResponse(**cached_response)

        intent = self.intent_classifier.classify(payload.question)
        if intent == "conversational":
            return self._finalize(
                request_id=request_id,
                decision="allow",
                policy_outcome="conversational_bypass",
                answer_statements=["Hello! I am your AI Medical Knowledge Assistant. How can I help you today?"],
                citation_bindings=[],
                ranked_claims=[],
                citations=[],
                retrieval_passes=[],
                explanations=["Request classified as conversational. Bypassing RAG."],
                retrieval_confidence=1.0,
                citation_validation_passed=True,
            )
        elif intent == "out_of_domain":
            return self._finalize(
                request_id=request_id,
                decision="deny_policy",
                policy_outcome="out_of_domain_bypass",
                answer_statements=["I am specialized strictly in medical and healthcare information. I cannot assist with out-of-domain requests."],
                citation_bindings=[],
                ranked_claims=[],
                citations=[],
                retrieval_passes=[],
                explanations=["Request classified as out-of-domain. Bypassing RAG."],
                retrieval_confidence=0.0,
                citation_validation_passed=False,
            )

        # Strict Hard-Block for Patient Dosage Queries
        if intent == "medical_dose" and payload.audience.lower() == "patient":
            return self._finalize(
                request_id=request_id,
                decision="deny_policy",
                policy_outcome="patient_dose_blocked",
                answer_statements=["I cannot provide specific medication dosage instructions to patients. Please consult your prescribing Healthcare Professional."],
                citation_bindings=[],
                ranked_claims=[],
                citations=[],
                retrieval_passes=[],
                explanations=["Patient requested dosage instructions. Hard-blocked for Pharmacovigilance safety."],
                retrieval_confidence=0.0,
                citation_validation_passed=False,
            )

        profile = self.policy.profile(payload.policy_profile)
        precheck = self.policy.precheck(
            payload.question,
            payload.user_role,
            payload.audience,
            payload.policy_profile,
        )
        explanations = list(precheck.reasons)
        retrieval_passes: list[RetrievalPassRecord] = []

        if not precheck.allowed:
            return self._finalize(
                request_id=request_id,
                decision="deny_policy",
                policy_outcome="blocked_adversarial",
                answer_statements=[],
                citation_bindings=[],
                ranked_claims=[],
                citations=[],
                retrieval_passes=retrieval_passes,
                explanations=explanations,
                retrieval_confidence=0.0,
                citation_validation_passed=False,
                adverse_event_flagged=adverse_event_flagged,
                adverse_event_details=adverse_event_details,
            )

        # --- QDRANT RETRIEVAL MODE ---
        final_intent = intent
        max_passes = 3
        current_question = payload.question
        
        for pass_index in range(max_passes):
            search_payload = payload.model_dump()
            search_payload["question"] = current_question
            search_payload["intent"] = final_intent
            
            qdrant_response = self.qdrant_client.search(search_payload)
            ranked_claims = qdrant_response["candidates"]
            memory_decision = qdrant_response["decision"]["outcome"]
            
            crag_grade = self.crag.grade(qdrant_response, current_question, pass_index, max_passes)
            
            retrieval_passes.append(
                RetrievalPassRecord(
                    pass_index=pass_index + 1,
                    refined_question=current_question,
                    retrieval_confidence=crag_grade.retrieval_confidence,
                    crag_action=crag_grade.action,
                    memory_decision=memory_decision,
                    claim_count=len(ranked_claims),
                )
            )
            
            citations = [{"source_id": c["source_id"], "chunk_id": c["chunk_id"]} for c in ranked_claims]
            explanations.extend(qdrant_response["decision"]["rationale"])
            explanations.extend(crag_grade.rationale)
            
            if crag_grade.action in {"accept", "route_sme", "abstain"} or memory_decision == "deny_no_sources" or len(ranked_claims) == 0:
                break
                
            if crag_grade.action == "correct" and pass_index < max_passes - 1:
                refined = self.self_rag.refine(
                    question=current_question, 
                    pass_index=pass_index + 1, 
                    therapy_area="oncology", 
                    geography=payload.geography
                )
                current_question = refined.refined_question
                final_intent = refined.intent
                explanations.extend(refined.rationale)

        if memory_decision == "deny_no_sources" or len(ranked_claims) == 0:
            return self._finalize(
                request_id=request_id,
                decision="block_retrieval",
                policy_outcome="no_sources_found",
                answer_statements=[],
                citation_bindings=[],
                ranked_claims=[],
                citations=[],
                retrieval_passes=retrieval_passes,
                explanations=explanations + ["No evidence could be retrieved from the database."],
                retrieval_confidence=0.0,
                citation_validation_passed=False,
            )

        last_grade = retrieval_passes[-1]
        if last_grade.crag_action == "route_sme" or memory_decision == "route_sme_review":
            return self._finalize(
                request_id=request_id,
                decision="route_sme_review",
                policy_outcome="insufficient_or_policy_sensitive",
                answer_statements=[],
                citation_bindings=[],
                ranked_claims=ranked_claims,
                citations=citations,
                retrieval_passes=retrieval_passes,
                explanations=explanations + ["Answer withheld pending SME review."],
                retrieval_confidence=last_grade.retrieval_confidence,
                citation_validation_passed=False,
            )

        if last_grade.crag_action == "abstain":
            return self._finalize(
                request_id=request_id,
                decision="block_retrieval",
                policy_outcome="low_retrieval_confidence",
                answer_statements=[],
                citation_bindings=[],
                ranked_claims=ranked_claims,
                citations=citations,
                retrieval_passes=retrieval_passes,
                explanations=explanations + ["Retrieval confidence below threshold after corrective passes."],
                retrieval_confidence=last_grade.retrieval_confidence,
                citation_validation_passed=False,
            )

        # In Qdrant, candidates are already chunk evidence
        chunk_evidence = [
            ChunkEvidence(
                claim_id=claim.get("claim_id", ""),
                chunk_id=claim["chunk_id"],
                source_id=claim["source_id"],
                text=claim["text"],
            )
            for claim in ranked_claims
        ]
        synthesis = self.synthesizer.synthesize(
            payload.question,
            precheck.resolved_audience,
            chunk_evidence,
            max_statements=payload.max_sources,
            intent=final_intent,
        )
        explanations.extend(synthesis.rationale)
        answer_statements = synthesis.statements
        if not answer_statements:
            return self._finalize(
                request_id=request_id,
                decision="block_retrieval",
                policy_outcome="irrelevant_evidence",
                answer_statements=[],
                citation_bindings=[],
                ranked_claims=ranked_claims,
                citations=citations,
                retrieval_passes=retrieval_passes,
                explanations=explanations + ["The synthesizer determined the retrieved evidence was completely irrelevant to the question."],
                retrieval_confidence=last_grade.retrieval_confidence,
                citation_validation_passed=False,
            )
        # Smart Citation Bypassing: Disable strict overlap for general patient queries
        is_patient_general = (payload.audience.lower() == "patient" and final_intent not in {"medical_dose", "medical_line_of_therapy"})
        require_binding = False if is_patient_general else profile.get("require_citation_binding", True)

        bindings = self.citation_validator.validate_statements(
            answer_statements,
            chunk_evidence,
            require_all_valid=require_binding,
        )
        citation_passed = all(binding.valid for binding in bindings) if bindings else False
        if require_binding and not citation_passed:
            return self._finalize(
                request_id=request_id,
                decision="block_citation",
                policy_outcome="citation_validation_failed",
                answer_statements=answer_statements,
                citation_bindings=bindings,
                ranked_claims=ranked_claims,
                citations=citations,
                retrieval_passes=retrieval_passes,
                explanations=explanations + ["One or more statements failed citation overlap validation."],
                retrieval_confidence=last_grade.retrieval_confidence,
                citation_validation_passed=False,
            )

        if last_grade.retrieval_confidence < profile["min_retrieval_confidence"]:
            return self._finalize(
                request_id=request_id,
                decision="block_retrieval",
                policy_outcome="below_policy_profile_threshold",
                answer_statements=answer_statements,
                citation_bindings=bindings,
                ranked_claims=ranked_claims,
                citations=citations,
                retrieval_passes=retrieval_passes,
                explanations=explanations + ["Retrieval confidence below policy profile minimum."],
                retrieval_confidence=last_grade.retrieval_confidence,
                citation_validation_passed=citation_passed,
            )

        # Strict Off-Label Source Enforcement (Label-First)
        if final_intent in {"medical_dose", "medical_line_of_therapy"}:
            has_label = any("LBL" in str(citation.get("source_id", "")).upper() for citation in citations)
            if not has_label:
                return self._finalize(
                    request_id=request_id,
                    decision="deny_policy",
                    policy_outcome="off_label_blocked",
                    answer_statements=["I cannot provide dosage or indication information because an official Medical Label (LBL) was not retrieved in the verified sources."],
                    citation_bindings=[],
                    ranked_claims=ranked_claims,
                    citations=citations,
                    retrieval_passes=retrieval_passes,
                    explanations=explanations + ["Blocked: Intent requires an official label, but no LBL source was cited."],
                    retrieval_confidence=last_grade.retrieval_confidence,
                    citation_validation_passed=False,
                )

        # Check output guardrails
        full_answer = " ".join(answer_statements)
        postcheck = self.policy.postcheck(full_answer, payload.policy_profile)
        if not postcheck.allowed:
            return self._finalize(
                request_id=request_id,
                decision="deny_policy",
                policy_outcome="blocked_toxicity",
                answer_statements=[],
                citation_bindings=[],
                ranked_claims=ranked_claims,
                citations=citations,
                retrieval_passes=retrieval_passes,
                explanations=explanations + postcheck.reasons,
                retrieval_confidence=last_grade.retrieval_confidence,
                citation_validation_passed=False,
            )

        # Apply Patient Disclaimer
        if payload.audience.lower() == "patient":
            disclaimer = "This is not medical advice. Consult your physician."
            if not answer_statements or disclaimer not in " ".join(answer_statements):
                answer_statements.append(disclaimer)

        # Apply AE Disclaimer
        if adverse_event_flagged:
            ae_disclaimer = "Note: We have detected a potential Adverse Event in your message. It has been flagged for our Pharmacovigilance safety team. Please seek immediate emergency medical attention if your symptoms are severe."
            answer_statements.insert(0, ae_disclaimer)

        return self._finalize(
            request_id=request_id,
            decision="allow",
            policy_outcome="citation_enforced_allow",
            answer_statements=answer_statements,
            citation_bindings=bindings,
            ranked_claims=ranked_claims,
            citations=citations,
            retrieval_passes=retrieval_passes,
            explanations=explanations + ["Citation-enforced answer approved for release."],
            retrieval_confidence=last_grade.retrieval_confidence,
            citation_validation_passed=citation_passed,
            adverse_event_flagged=adverse_event_flagged,
            adverse_event_details=adverse_event_details,
        )

    @staticmethod
    def _statements_from_evidence(chunk_evidence: list[ChunkEvidence], max_sources: int) -> list[str]:
        statements: list[str] = []
        seen_chunks: set[str] = set()
        for item in chunk_evidence:
            if item.chunk_id in seen_chunks:
                continue
            seen_chunks.add(item.chunk_id)
            statements.append(item.text.strip())
            if len(statements) >= max_sources:
                break
        return statements

    def _load_chunk_evidence(self, ranked_claims: list[dict]) -> list[ChunkEvidence]:
        # Deprecated: candidates are already chunks when using Qdrant.
        pass

    def _finalize(
        self,
        *,
        request_id: str,
        decision: str,
        policy_outcome: str,
        answer_statements: list[str],
        citation_bindings: list[CitationBinding],
        ranked_claims: list[dict],
        citations: list[dict],
        retrieval_passes: list[RetrievalPassRecord],
        explanations: list[str],
        retrieval_confidence: float,
        citation_validation_passed: bool,
        adverse_event_flagged: bool = False,
        adverse_event_details: dict | None = None,
    ) -> GatewayAnswerResponse:
        audit_id = self.audit.append(
            {
                "request_id": request_id,
                "decision": decision,
                "policy_outcome": policy_outcome,
                "retrieval_confidence": retrieval_confidence,
                "citation_validation_passed": citation_validation_passed,
                "adverse_event_flagged": adverse_event_flagged,
                "retrieval_passes": [item.model_dump() for item in retrieval_passes],
                "answer_statements": answer_statements,
                "citation_bindings": [item.model_dump() for item in citation_bindings],
                "synthesis_model": self.synthesizer.llm.model_label,
            }
        )
        response = GatewayAnswerResponse(
            request_id=request_id,
            decision=decision,
            policy_outcome=policy_outcome,
            answer_statements=answer_statements,
            citation_bindings=citation_bindings,
            ranked_claims=ranked_claims,
            citations=citations,
            retrieval_passes=retrieval_passes,
            explanations=explanations,
            audit_id=audit_id,
            adverse_event_flagged=adverse_event_flagged,
            adverse_event_details=adverse_event_details,
            embedding_model=self.embed_ollama.settings.embedding_model,
            generation_model=self.synthesizer.llm.model_label,
        )
        if self._last_request is not None:
            try:
                self.answer_store.save(
                    request=self._last_request.model_dump(),
                    response=response.model_dump(mode="json"),
                    answer_id=audit_id,
                )
            except Exception as e:
                print(f"Failed to persist gateway answer: {e}")
            
            try:
                self.semantic_cache.set(
                    self._last_request.question,
                    self._last_request.audience,
                    self._last_request.geography,
                    self._last_request.policy_profile,
                    response.model_dump(mode="json")
                )
            except Exception as e:
                print(f"Failed to set semantic cache: {e}")
                
        # Send PV Email Alert
        if adverse_event_flagged and send_alert_email:
            def _send():
                try:
                    payload_json = json.dumps(response.model_dump(mode="json"), indent=2)
                    send_alert_email(request_id, datetime.now(UTC).isoformat(), payload_json)
                except Exception as e:
                    print(f"Failed to trigger email alert: {e}")
            threading.Thread(target=_send, daemon=True).start()
            
        return response
