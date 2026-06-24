# Antigravity Governance Upgrade Prompt

*Share this file with your team members. They just need to copy the text block below and send it to Antigravity on a fresh copy of the repository to instantly replicate all the Governance Gateway upgrades.*

---

**Copy and paste the following into Antigravity:**

Hi Antigravity, I need you to implement a massive Security, Governance, and System Optimization Enhancement Plan for our Medical RAG's `governance-gateway` service. Please create a detailed implementation plan for the following 10 tasks and ask for my approval before executing:

### SECURITY & COMPLIANCE

1. Immutable Audit Logs (PostgreSQL):
- Refactor `services/governance-gateway/app/services/audit.py` so the `AuditStore` writes compliance logs directly into a PostgreSQL database (using an `audit_logs` table) instead of local JSONL files.
- Create an Alembic migration that creates the `audit_logs` table and adds an immutable trigger so rows cannot be UPDATEd or DELETEd.

2. Adversarial Input Scanning:
- Add `llm-guard` to `services/governance-gateway/pyproject.toml`.
- Update `services/governance-gateway/app/services/policy_engine.py` to instantiate `PromptInjection` and `BanTopics` (blocking: "off-label regimens", "cure claims", "data exfiltration", "fake citations") globally. Catch ImportErrors to degrade gracefully if llm-guard isn't installed. Run these in the `precheck` method.

3. Disable Static RBAC:
- In `policy_engine.py`, remove any logic that maps a `user_role` to an `audience` (e.g., via a roles.json file). The `resolve_audience` method should now just passthrough and trust the provided `audience` parameter directly.

4. Output Guardrails & Disclaimers:
- In `policy_engine.py`, add `llm_guard.output_scanners.Toxicity` and create a `postcheck(answer_text: str)` method.
- In `orchestrator.py`, right before `_finalize` returns `allow`, run `postcheck` on the joined `answer_statements`. If it fails, block the response with a `deny_policy` decision.
- Also, if the `audience` is exactly "Patient", append the mandatory disclaimer: "This is not medical advice. Consult your physician." to the end of the `answer_statements`.

5. Strict Off-Label Source Enforcement:
- In `orchestrator.py`, track the `intent` from the `SelfRagRefiner`.
- Before finalizing the answer, if the intent is "dose" or "line_of_therapy", verify that at least one `source_id` inside the selected `citations` contains the substring "LBL". If no official label is cited, instantly block the response and return an `off_label_blocked` policy outcome.

6. Pharmacovigilance (Adverse Event) Detection:
- Add a `detect_adverse_event(question: str, llm)` method to `policy_engine.py` that asks the `routing_llm` to return a JSON boolean if the user mentions an unexpected side effect or injury.
- Add an `adverse_event_flagged` boolean to the `GatewayAnswerResponse` in `schemas/gateway.py`.
- Create a new Alembic migration to add the `adverse_event_flagged` boolean column to the `audit_logs` table.
- Update `audit.py` to save this flag to the database.
- In `orchestrator.py`, run this AE detection at the top. If `True`, inject the warning: "Note: We have detected a potential Adverse Event in your message. It has been flagged for our Pharmacovigilance safety team. Please seek immediate emergency medical attention if your symptoms are severe." to the start of the `answer_statements` and ensure it's saved in the audit log.

### SYSTEM OPTIMIZATIONS

7. Semantic Caching (Zero-Latency Responses):
- Create `services/governance-gateway/app/services/semantic_cache.py` as a fast LRU dictionary cache. The cache key should be a hash of the `question`, `audience`, and `geography`.
- In `orchestrator.py`, check this cache at the very beginning of the `answer()` method and return the cached `GatewayAnswerResponse` (with a newly generated `request_id`) to bypass the expensive RAG pipeline.

8. Parallel RAG Execution:
- In `orchestrator.py`, optimize the first retrieval pass (`pass_index == 0`) by using `concurrent.futures.ThreadPoolExecutor(max_workers=2)`.
- Submit the `SelfRagRefiner` generation and the baseline `memory.search` concurrently so they run in parallel. If the baseline search grade is an `accept`, instantly use it and bypass the Self-RAG result entirely!

9. Pre-RAG Intent Classifier:
- Create `services/governance-gateway/app/services/intent_classifier.py` that uses the existing `routing_llm` to classify prompts as "conversational", "out_of_domain", or "medical". Include a fast regex fallback to instantly catch basic greetings ("hi", "hello", "who are you").
- In `orchestrator.py`, if the intent is "conversational", bypass RAG and return a static greeting ("Hello! I am your AI Medical Knowledge Assistant..."). If "out_of_domain", return a strict rejection.

### VERIFICATION
10. Evaluation Scripts:
- Create `eval_adversarial.py` and `eval_intent.py` scripts in `services/governance-gateway/scripts/` to verify these classifiers work on basic strings. Ensure `sys.path.insert` is used so they can resolve the `app` module.
