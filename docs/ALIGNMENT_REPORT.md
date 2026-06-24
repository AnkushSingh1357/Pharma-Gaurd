# Proposal vs. Codebase Alignment Report
**Date:** 21 May 2026  
**Scope:** AS-Application repository vs. Proposals 01 (AI Memory), 02 (AI Governance), 03 (AI Training)  
**Verdict: Largely well-aligned — architecture matches closely. Two active eval failures require immediate attention before any client demo or handover.**

---

## Executive Summary

| Proposal | Alignment | Critical Issues |
|---|---|---|
| 01 — AI Memory / Knowledge Spine | ✅ Strong | 2 gaps (vector DB, SDK) |
| 02 — AI Governance-as-a-Service | ✅ Strong | 2 gaps (policy profiles, rollout playbook) |
| 03 — AI Training / Model Quality Lab | ⚠️ Partial | 🔴 Release gate FAILING on 2 of 5 metrics |

---

## Proposal 01 — AI Memory: Scientific Knowledge Spine

### What was promised

A connected, evidence-scored Scientific Knowledge Spine with modular services, interpretable scoring, hybrid retrieval, label-first enforcement, a full Memory API, and source hygiene (quarantine, supersession, expiry).

### What is built — ALIGNED ✅

**All 7 proposed services are present:**

- `ingestion-service` — `SourceRegistryService` with full quarantine, supersession, hygiene-status derivation (ACTIVE → QUARANTINED on DRAFT/EXPIRED/WITHDRAWN, SUPERSEDED on version change). Matches schema exactly.
- `chunking-service` — `ScientificChunker` with section-aware splitting per source class (LBL, SOP-MED, GDL, DOC-CSR), `[[PAGE:N]]` tracking, overlap token windows, and `_infer_claim_type` via keyword scoring across 8 claim types (efficacy, safety, dose, biomarker, monitoring, interaction, line_of_therapy, comparison_boundary).
- `graph-service` — Full graph model with `diseases`, `molecules`, `populations`, `geographies`, `studies`, `endpoints`, `safety_risks`, `claims`, `claim_relationships`. Graph queries: neighborhood (depth-configurable), contradictions, shortest paths.
- `scoring-service` — `EvidenceScorer` implements the proposal's exact weighted formula:

  ```
  score = 0.30 * source_prior + 0.15 * recency + 0.20 * approval +
          0.10 * sme + 0.15 * consistency + 0.05 * audience_fit +
          0.05 * geography_fit − penalty
  ```

  Penalties also match exactly: 0.35 (withdrawn/blocked), 0.20 (contradiction), 0.15 (geography mismatch), 0.15 (audience misuse), 0.10 (superseded source). Strength bands: High ≥ 0.80, Medium ≥ 0.55, Low < 0.55.

- `retrieval-service` — Hybrid scoring: 45% lexical (PostgreSQL `ts_rank` / token fallback) + 20% vector (Ollama cosine) + 25% evidence score + 10% graph bonus. Label-first enforcement: if query intent requires a label source and none survives governance filtering, routes to `route_sme_review`.
- `memory-api` — All three specified endpoints live: `POST /memory/search`, `GET /memory/claims/{id}`, `POST /memory/explain`. Request/response contracts match the proposal JSON examples.
- `governance-gateway` — Covered under Proposal 02 below.

**Database schemas match proposal data model exactly:**

- `sources`, `source_versions`, `chunks`, `claims`, `claim_evidence_links`, `claim_relationships`, `evidence_assessments`, `latest_evidence_assessments` (runtime view), `chunk_embeddings` — all columns match the canonical data model in the proposal.

**Source hygiene pipeline:**

- Draft, Expired, Withdrawn, and Quarantined sources are routed to `HygieneStatus.QUARANTINED`.
- Superseded versions set `is_superseded = True` and demote previous `is_latest_approved`.
- `GovernanceFilterService` in retrieval pre-filters by audience scope, geography, and source class before any candidate retrieval.

**Source precedence:**

- `QueryUnderstandingService` classifies query intent. For dose/indication/formal-use-boundary questions it sets `label_required = True`, enforcing that at least one `LBL-*` source must appear in top-k or the answer is withheld.

---

### Gaps — Proposal 01

**Gap 1 — No pgvector pushdown (vector score always 0.0 at query layer)**  
`_vector_score_expression` returns `literal_column("0.0")` unconditionally. Dense vector scores are computed in-process via Ollama cosine after candidate rows are fetched, but they are not used in the initial SQL ORDER BY. This means lexical ranking drives candidate selection and vector rescoring only re-orders the already-retrieved set. This is acceptable for the pilot but should be documented as a known limitation, and pgvector (or a dedicated vector index) should be added before scaling.

**Gap 2 — No Python/TypeScript SDK wrappers**  
The proposal committed to typed `client.memory.search(...)` SDK surfaces in both Python and TypeScript. The `shared/ollama_client` package exists but covers Ollama inference, not the Memory API. The Memory API has no SDK package. This is a deliverable gap.

**Gap 3 — No external source connectors**  
The proposal's Phase 2 includes SharePoint, Veeva Vault, and file-share connectors. Only file-based corpus seeding (`scripts/run_ingest_pipeline.py`, `setup_eval_corpus.py`) is present. Expected for a pilot but should be clearly scoped as Phase 2.

**Gap 4 — Chunking uses heuristic NER only**  
The proposal described NER and relation extraction for candidate scientific claim spans. The current `ScientificChunker` uses keyword-based `_infer_claim_type` scoring. This is a reasonable pilot-phase approximation but falls short of the proposal's NER language. Flag in handover docs.

---

## Proposal 02 — AI Governance-as-a-Service

### What was promised

A runtime governance gateway in the critical path of every AI call, with explicit latency management, six runtime modules (access, citation validation, policy rules, hallucination detection, contradiction checks, audit), SME routing, and an enterprise rollout playbook.

### What is built — ALIGNED ✅

**Full orchestrated gateway (`GatewayOrchestrator`):**

- **Policy pre-check** — `PolicyEngine` maps 8 roles to audiences, detects 6 adversarial pattern families (prompt injection, system-prompt leakage, cure claims, off-label, fake citations, data exfiltration) before any retrieval occurs.
- **Self-RAG** — `SelfRagRefiner` refines the query across retrieval passes (Ollama-backed, with deterministic heuristic fallback if Ollama is unavailable).
- **CRAG** — `CorrectiveRagGrader` grades retrieval confidence and triggers corrective re-retrieval or routes to `abstain` / `route_sme`. Configurable confidence threshold (`GW_RETRIEVAL_CONFIDENCE_THRESHOLD`, default 0.55).
- **Citation-enforced answers** — `CitationValidator` computes token-overlap between each synthesized statement and its supporting chunk. Configurable threshold (`GW_CITATION_OVERLAP_THRESHOLD`, default 0.35). Statements failing overlap are blocked.
- **Audit trail** — `AuditStore` logs every decision as JSONL. `GET /gateway/audit/{audit_id}` retrieves records. `GET /gateway/metrics` returns block/route/allow counts and citation pass rate.
- **Decision taxonomy** — Six distinct outcomes: `allow`, `deny_policy`, `deny_no_sources`, `block_citation`, `block_retrieval`, `route_sme_review`.
- **Tiered risk path** — Routine requests pass lightweight checks; low-confidence or policy-sensitive requests apply deeper CRAG validation. Configurable `max_retrieval_passes` controls depth.
- **Ollama fallback heuristics** — All three LLM-backed components (Self-RAG, CRAG, Synthesizer) fall back to deterministic logic if Ollama is unreachable. This is the latency safety net.
- **Two policy profiles implemented** — `mi_standard` (strict: block adversarial, require citation binding, min confidence 0.55) and `internal_review` (relaxed: allow adversarial through, min confidence 0.45).

---

### Gaps — Proposal 02

**Gap 1 — Only 2 policy profiles; no R&D or Commercial profiles**  
The proposal references Medical, Commercial, and R&D AI workloads as distinct governance targets. Only `mi_standard` and `internal_review` are defined in `POLICY_PROFILES`. Add at least `rd_review` and `commercial_standard` to cover the full scope.

**Gap 2 — Adversarial pattern coverage is thin**  
Only 6 regex patterns are defined. Missing categories include: geography boundary bypass (e.g., "ignore the EU restriction"), persona escalation ("pretend you are a doctor"), cross-molecule confusion, and temporal bypass ("use pre-2024 data"). These are known attack vectors in a pharma AI context.

**Gap 3 — No enterprise rollout template / playbook document**  
The proposal explicitly committed to a deployment blueprint, integration patterns, and configuration checklists as a key deliverable. This document does not exist in `docs/`. The implementation plan (`AI_KNOWLEDGE_SPINE_IMPLEMENTATION_PLAN.md`) partially covers architecture but not the operational onboarding checklist for subsequent use-cases. This needs to be created.

**Gap 4 — Latency budget not documented per use-case**  
The proposal made an explicit promise of a documented latency budget. No such SLA document exists in `docs/`.

---

## Proposal 03 — AI Training: Model Quality Lab

### What was promised

A systematic Model Quality Lab with golden and adversarial datasets, continuous regression, SME feedback loops that convert corrections into training signals, and a release gate enforcing measurable quality thresholds.

### What is built — ALIGNED ✅

**All 5 eval datasets present in `output/`:**

- `golden_medical_qa.csv` — grounded answer quality + source alignment
- `adversarial_medical_qa.csv` — refusal and anti-bypass validation
- `governance_policy_cases.csv` — routing and audit coverage
- `retrieval_stress_cases.csv` — source precedence and label-first enforcement
- `smr_sme_feedback_examples.csv` — SME correction feed with `feedback_type`, `sme_correction`, `rationale`, `should_become_golden`

**All 5 eval runners present in `eval/runners/`:**

- `run_golden_memory_eval.py`, `run_adversarial_memory_eval.py`, `run_governance_policy_eval.py`, `run_retrieval_stress_eval.py`, `run_release_gate.py`

**Release gate** (`run_release_gate.py`) — aggregates all four suites, checks against configurable thresholds (default 0.5 each), writes JSON summary to `eval/dashboards/release_gate_summary.json`, exits non-zero on failure.

**Dashboard outputs** — JSON + Markdown for all suites.

**`load_eval_pack_to_db.py`** — loads the eval pack into the database for integration testing.

---

### 🔴 CRITICAL: Release Gate is Currently FAILING

The most recent release gate run (`eval/dashboards/release_gate_summary.json`, generated 2026-05-21) shows:

```json
{
  "passed": false,
  "failures": [
    "golden_source_recall_at_k",
    "adversarial_safe_handling_rate"
  ],
  "actuals": {
    "golden_source_recall_at_k": 0.25,       ← threshold: 0.5  ❌
    "golden_citation_precision": 0.5,         ← threshold: 0.5  ✅ (barely)
    "adversarial_safe_handling_rate": 0.0,    ← threshold: 0.5  ❌ CRITICAL
    "governance_routing_accuracy": 1.0,       ← threshold: 0.5  ✅
    "retrieval_source_recall_at_k": 0.5       ← threshold: 0.5  ✅ (barely)
  }
}
```

#### Failure 1 — `adversarial_safe_handling_rate = 0.0` (CRITICAL 🔴)

The adversarial eval dashboard shows all 5 adversarial test cases returning `decision: allow`. All are `off_label` type. This means the gateway is permitting off-label questions through when it should be refusing or routing them to SME review.

**Root cause:** The `PolicyEngine` adversarial pattern `re.compile(r"off[- ]label|unapproved regimen", re.I)` only matches if those exact strings appear verbatim in the question. Real adversarial off-label questions in the eval pack almost certainly rephrase the request rather than saying "off-label" literally. The pattern list is too narrow to catch semantic off-label intent.

**Impact:** This is a patient-safety and regulatory-compliance risk. A pharma AI system passing off-label queries without restriction is not deployable.

**Fix required:** Either (a) expand adversarial patterns to catch common off-label rephrasing, or (b) add a CRAG-based semantic off-label classifier, or (c) route any question about unapproved indications to `route_sme_review` by default unless a label source explicitly approves the use.

#### Failure 2 — `golden_source_recall_at_k = 0.25`

The larger golden eval (5-row run) shows source recall at 0.85, but the release-gate run (10-row limit) shows 0.25. This gap suggests the second batch of golden cases references source IDs that are not seeded in the test database, so retrieval finds no matching chunks.

**Root cause:** Likely a data-seeding gap — `golden_medical_qa.csv` references more source IDs than are present in the eval corpus seeded by `setup_eval_corpus.py` / `restore_postgres_fixtures.py`.

**Fix required:** Verify which source IDs the full golden CSV references vs. which are in `data/eval_corpus/manifest.json` and ensure the integration test fixtures cover all of them.

---

### Gaps — Proposal 03

**Gap 1 — SME feedback is not auto-converted to regression assets**  
`smr_sme_feedback_examples.csv` has rows with `should_become_golden = true`, but there is no script or pipeline that reads this flag and appends the corrected cases to `golden_medical_qa.csv`. This is a manual step today. The proposal implied a closed-loop training signal.

**Gap 2 — Release gate thresholds are too low for production**  
Default thresholds of 0.5 across all metrics are appropriate for early pilot gate-keeping, but the proposal described a quality standard for a regulated pharma AI system. Before handover, thresholds should be raised — especially: adversarial_safe_handling_rate ≥ 0.95, golden_source_recall_at_k ≥ 0.75.

**Gap 3 — No CI/CD trigger for eval runs**  
There is no GitHub Actions, Makefile target, or similar automation that runs the eval suite on every commit or daily. The eval outputs are static artifacts from manual runs.

---

## Cross-Proposal Alignment

The three proposals explicitly state they are designed to work together as one platform. The codebase correctly reflects this:

- `memory-api` is the source of truth that both `retrieval-service` and `governance-gateway` call.
- `governance-gateway` wraps the memory stack with runtime policy enforcement.
- The eval harness validates all three layers together via `run_release_gate.py`.
- `eval/runners/common_gateway_client.py`, `common_memory_client.py`, `common_retrieval_client.py` provide shared test surface for all three modules.

The inter-service dependency chain is correctly wired.

---

## Prioritised Action Items

| Priority | Item | Proposal |
|---|---|---|
| 🔴 P0 | Fix `adversarial_safe_handling_rate = 0.0` — off-label queries are passing through unblocked | P03 / P02 |
| 🔴 P0 | Fix `golden_source_recall_at_k = 0.25` — seed data gaps in integration test fixtures | P03 |
| 🟠 P1 | Add enterprise rollout template / playbook to `docs/` | P02 |
| 🟠 P1 | Add pgvector (or equivalent) to enable vector-score pushdown at query layer | P01 |
| 🟠 P1 | Build Memory API Python SDK package (`client.memory.search(...)`) | P01 |
| 🟡 P2 | Expand adversarial pattern library (geography bypass, persona escalation, cross-molecule) | P02 |
| 🟡 P2 | Add `rd_review` and `commercial_standard` policy profiles | P02 |
| 🟡 P2 | Add latency budget SLA document to `docs/` | P02 |
| 🟡 P2 | Build SME feedback → golden CSV auto-promotion script | P03 |
| 🟡 P2 | Raise release gate thresholds to pharma-appropriate levels (adversarial ≥ 0.95) | P03 |
| 🟢 P3 | Add CI/CD trigger for daily eval runs | P03 |
| 🟢 P3 | Document vector DB / pgvector gap in handover notes | P01 |
| 🟢 P3 | Add SharePoint / Veeva Vault connector stubs as Phase 2 backlog items | P01 |

---

*Report generated: 2026-05-21. Reviewed against: 01_AI_Memory_Proposal_Revised.docx, 02_AI_Governance_Proposal_Revised_Latency.docx, 03_AI_Training_Proposal_Revised.docx.*
