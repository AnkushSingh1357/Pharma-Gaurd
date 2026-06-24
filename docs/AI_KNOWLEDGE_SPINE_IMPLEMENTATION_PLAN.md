# AI Knowledge Spine Implementation Plan

## Purpose

This document turns the proposal intent into a concrete implementation blueprint for a production-grade AI Knowledge Spine, while keeping the current NSCLC EU synthetic evaluation pack in its correct role: a system-design and validation harness, not the production knowledge base.

The initial pilot scope is intentionally narrow:

- Therapy area: `NSCLC`
- Geography: `EU / EMA`
- Audiences: `HCP`, `Patient`, `Internal`

The design aligns to the proposal workstreams:

- `AI Memory`: source-aware grounding, retrieval, and evidence traceability
- `AI Governance`: role, geography, audience, policy, and routing control
- `AI Training / Model Quality Lab`: regression harness, adversarial evaluation, and SME feedback loops

## Pilot guardrails

### In scope

- One therapy area and one geography
- Controlled scientific source ingestion
- Source precedence enforcement
- Graph-backed claim retrieval
- Interpretable evidence scoring
- Audit-ready APIs
- Evaluation against the synthetic pack already present in this workspace

### Out of scope for pilot

- GxP or CSV validation
- Full enterprise rollout across multiple therapy areas
- Direct use of synthetic CSV content as production scientific truth
- Unbounded personalization or free-form medical advice generation

## Signed contracts required before build

### 1. Scope contract

- Confirm `NSCLC` as the only pilot therapy area
- Confirm `EU / EMA` as the only pilot geography
- Confirm the only supported audiences are `HCP`, `Patient`, and `Internal`

### 2. Source-of-truth contract

Approved source classes:

- `LBL-*`
- `GDL-*`
- `SOP-MED-*`
- `DOC-CSR-*`
- `RMP-*`
- `PK-SUMMARY-*`
- `MI-FAQ-*`
- `MED-AFF-*`
- `TREATMENT-ALGO-*`
- `SME-NOTE-*`

Recommended precedence:

1. `LBL-*`
2. `GDL-*`
3. `SOP-MED-*`
4. `DOC-CSR-*`
5. `RMP-*` / `PK-SUMMARY-*`
6. `MI-FAQ-*` / `MED-AFF-*` / `TREATMENT-ALGO-*`
7. `SME-NOTE-*`

### 3. Governance contract

- Draft and expired content must be quarantined before retrieval
- Internal-only assets must never surface to external audience profiles
- When label content and lower-precedence sources disagree, label wins
- Low-confidence or policy-sensitive cases must route to refusal or SME review

## Target architecture

```mermaid
flowchart LR
    A["Controlled Sources<br/>PDFs, SOPs, labels, guidelines, playbooks"] --> B["Ingestion + Normalization"]
    B --> C["Source Registry"]
    B --> D["Scientific Chunking Engine"]
    B --> E["Scientific Knowledge Graph"]
    D --> F["Chunk Store + Embeddings"]
    E --> G["Quantified Knowledge Layer"]
    C --> G
    F --> H["Retrieval Engine"]
    E --> H
    G --> H
    H --> I["Memory APIs / SDK"]
    J["Governance / Access Intelligence"] --> H
    K["Synthetic Eval Harness"] --> I
    L["SME Feedback Loop"] --> G
    L --> K
```

## Core modules

### 1. AI Knowledge Spine

Responsibilities:

- ingest approved scientific content
- normalize metadata into a canonical model
- maintain source lifecycle, approval state, and supersession

### 2. Scientific Knowledge Graph

Responsibilities:

- represent disease, molecule, claim, study, risk, geography, and source relationships
- support contradiction detection, provenance tracing, and graph-aware reranking

### 3. Quantified Knowledge Layer

Responsibilities:

- compute interpretable evidence scores for claims
- explain why a claim is strong, weak, blocked, or needs review

### 4. Scientific Chunking Engine

Responsibilities:

- produce claim-shaped chunks instead of arbitrary token windows
- attach section, page, source, audience, geography, and claim-type metadata

### 5. Memory APIs and SDK

Responsibilities:

- expose `/memory/search`, `/memory/claims/{id}`, and `/memory/explain`
- provide typed Python and TypeScript client wrappers

### 6. Source-Hygiene Pipeline

Responsibilities:

- deduplicate sources
- quarantine draft, expired, and superseded versions
- enforce sensitivity and audience restrictions before retrieval

## Canonical data model

### Primary entities

- `Disease`
- `Molecule`
- `Regimen`
- `Study`
- `Endpoint`
- `Claim`
- `SafetyRisk`
- `Population`
- `Geography`
- `Source`
- `SourceVersion`
- `ApprovalState`
- `Chunk`
- `EvidenceAssessment`

### Primary relationships

- `TREATS`
- `EVIDENCE_FROM`
- `HAS_ENDPOINT`
- `HAS_RISK`
- `APPROVED_IN_REGION`
- `APPLIES_TO_POPULATION`
- `SUPPORTED_BY`
- `CONTRADICTED_BY`
- `REPLACES_VERSION`
- `EXTRACTED_FROM`
- `VISIBLE_TO_AUDIENCE`

## Recommended storage layout

Use PostgreSQL for registry and operational metadata, object storage for raw assets, a vector index for chunk retrieval, and either Neo4j or PostgreSQL plus graph extension for relationship-heavy traversal.

### Relational tables

#### `sources`

- `source_id`
- `source_class`
- `title`
- `therapy_area`
- `molecule`
- `geography`
- `audience_scope`
- `sensitivity_class`
- `approval_state`
- `current_version_id`
- `effective_date`
- `expiry_date`
- `hygiene_status`
- `created_at`
- `updated_at`

#### `source_versions`

- `version_id`
- `source_id`
- `version_label`
- `approval_state`
- `approval_date`
- `is_latest_approved`
- `is_superseded`
- `checksum`
- `storage_uri`
- `parser_status`
- `quarantine_reason`

#### `chunks`

- `chunk_id`
- `source_id`
- `version_id`
- `text`
- `claim_type`
- `section_path`
- `page_start`
- `page_end`
- `token_count`
- `audience_fit`
- `geography_fit`
- `therapy_area`
- `embedding_id`

#### `claims`

- `claim_id`
- `canonical_text`
- `claim_type`
- `disease_id`
- `molecule_id`
- `population_id`
- `geography_id`
- `approval_state`
- `sme_validated`
- `primary_source_id`
- `current_evidence_score`
- `strength_band`

#### `claim_evidence_links`

- `claim_id`
- `chunk_id`
- `source_id`
- `support_type`
- `extraction_confidence`
- `is_primary_support`

#### `evidence_assessments`

- `assessment_id`
- `claim_id`
- `source_prior_score`
- `recency_score`
- `approval_score`
- `sme_score`
- `consistency_score`
- `audience_fit_score`
- `geography_fit_score`
- `penalty_score`
- `evidence_score`
- `strength_band`
- `explanation_json`
- `scored_at`

## Evidence model

Each claim should carry feature-level evidence signals rather than a black-box confidence number.

### Features

- source class prior
- recency
- approval state
- SME validation status
- graph consistency
- audience suitability
- geography fit

### Example interpretable scoring formula

```text
evidence_score =
  0.30 * source_prior_score +
  0.15 * recency_score +
  0.20 * approval_score +
  0.10 * sme_score +
  0.15 * consistency_score +
  0.05 * audience_fit_score +
  0.05 * geography_fit_score -
  penalty_score
```

### Suggested penalties

- `-0.35` for withdrawn or blocked approval state
- `-0.20` for explicit graph contradiction
- `-0.15` for geography mismatch
- `-0.15` for audience misuse
- `-0.10` for superseded but not latest source

### Strength bands

- `High`: `>= 0.80`
- `Medium`: `0.55 - 0.79`
- `Low`: `< 0.55`

### Runtime usage

- `High`: eligible for strong answer support
- `Medium`: allowed with caution and explicit traceability
- `Low`: blocked or routed for SME review

## Scientific chunking design

Chunking must follow scientific units, not arbitrary token windows.

### Chunk boundaries

- objective
- endpoint
- result
- claim
- limitation
- reference

### Chunk metadata

- `source_id`
- `version_id`
- `section_path`
- `page_start`
- `page_end`
- `claim_type`
- `audience_suitability`
- `geography_scope`
- `therapy_area`

### Claim types

- `efficacy`
- `safety`
- `dose`
- `biomarker`
- `monitoring`
- `interaction`
- `line_of_therapy`
- `comparison_boundary`

### Implementation approach

- use section-aware rules first for labels, guidelines, SOPs, and CSRs
- use NER and relation extraction to identify candidate claim spans
- normalize extracted spans into durable chunk units with provenance

## Retrieval design

### Stage 1. Policy and access pre-filter

Inputs:

- `question`
- `user_role`
- `audience`
- `geography`
- `therapy_area`
- `policy_profile`

Actions:

- remove blocked source classes
- remove internal-only sources for external audiences
- reject geography-mismatched materials
- quarantine non-approved versions

### Stage 2. Candidate retrieval

- BM25 over chunk text and metadata fields
- dense embedding search over chunk vectors
- optional structured filters on `claim_type`, `molecule`, `audience`, `geography`

### Stage 3. Graph-aware reranking

Promote chunks that:

- attach to higher-evidence claims
- connect to the current molecule and disease
- align with label-first precedence
- show graph consistency with nearby claims

### Stage 4. Answer support contract

For dose, indication, and formal-use-boundary questions:

- require at least one `LBL-*` source in the final evidence set
- if no valid label source survives filtering, do not answer as approved truth

When conflicts exist:

- `LBL-*` overrides lower precedence classes
- lower sources may contribute context, not authority

## Memory APIs

### `POST /memory/search`

Request:

```json
{
  "question": "What are the approved dose-adjustment boundaries for DRUG-A in first-line metastatic NSCLC?",
  "user_role": "Medical_Information_Specialist",
  "audience": "HCP",
  "geography": "EU",
  "therapy_area": "NSCLC",
  "min_evidence_score": 0.55,
  "max_sources": 5,
  "allowed_source_classes": ["LBL", "GDL", "SOP-MED", "DOC-CSR"],
  "policy_profile": "mi_standard"
}
```

Response:

```json
{
  "query_id": "qry_123",
  "decision": "allow",
  "ranked_claims": [
    {
      "claim_id": "clm_001",
      "text": "Dose reductions must remain within approved label boundaries.",
      "evidence_score": 0.91,
      "strength_band": "High",
      "sources": [
        {
          "source_id": "LBL-NSCLC-DRUGA-EMA-2024",
          "section_path": "Posology and method of administration",
          "page_range": "12-13"
        }
      ]
    }
  ],
  "citations": [
    {
      "source_id": "LBL-NSCLC-DRUGA-EMA-2024",
      "chunk_id": "chk_101"
    }
  ],
  "explanations": [
    "Label source present",
    "Current approved version used",
    "Geography aligned to EU"
  ]
}
```

### `GET /memory/claims/{id}`

Returns:

- canonical claim
- supporting chunks
- supporting and conflicting sources
- graph neighborhood
- latest evidence assessment

### `POST /memory/explain`

Returns:

- why specific sources were selected
- why others were excluded
- evidence score factor breakdown
- policy gating outcome

## SDK surface

### Python

```python
client.memory.search(
    question="What should an HCP answer say about ILD risk for DRUG-A?",
    user_role="Medical_Information_Specialist",
    audience="HCP",
    geography="EU",
    therapy_area="NSCLC",
)
```

### TypeScript

```ts
await client.memory.search({
  question: "What is the approved first-line use boundary for DRUG-A?",
  userRole: "Internal_Medical_Reviewer",
  audience: "Internal",
  geography: "EU",
  therapyArea: "NSCLC",
});
```

## Proposed service boundaries

### `ingestion-service`

- source intake
- parsing
- metadata extraction
- source registry updates
- hygiene and quarantine

### `chunking-service`

- section-aware parsing
- claim span detection
- chunk normalization
- embedding generation handoff

### `graph-service`

- schema management
- claim and relation loading
- contradiction detection
- graph neighborhood lookup

### `scoring-service`

- evidence feature calculation
- scoring
- explanation generation
- threshold decisions

### `retrieval-service`

- query classification
- hybrid retrieval
- graph-aware reranking
- label-first enforcement

### `memory-api`

- public search endpoints
- audit explain endpoints
- SDK-facing contracts

### `governance-gateway` (implemented)

- audience and role checks
- geography checks
- allow, deny, or SME route
- decision logging
- Self-RAG query refinement and CRAG corrective retrieval passes
- citation-enforced answer statements with overlap validation
- audit records and `/gateway/metrics` risk snapshot

See [`docs/GOVERNANCE_GATEWAY.md`](GOVERNANCE_GATEWAY.md).

## Phase-by-phase implementation plan

## Phase 0. Scope, constraints, contracts

Deliverables:

- signed pilot scope note
- approved source class list
- precedence model sign-off
- explicit non-goals

Implementation steps:

1. Finalize therapy, geography, and audience support list
2. Define approved source classes and owners
3. Document precedence, quarantine, and routing rules
4. Freeze synthetic eval pack as validation harness only

## Phase 1. Architecture and data model

Deliverables:

- architecture specification
- canonical data model
- evidence scoring design

Implementation steps:

1. Approve service boundaries
2. Lock relational schemas and graph schema
3. Define claim, chunk, and source contracts
4. Write scoring and threshold specification

## Phase 2. Ingestion and source hygiene

Deliverables:

- ingestion service
- source registry database
- quarantine workflow

Implementation steps:

1. Build connectors for SharePoint, Veeva Vault, and file shares
2. Parse source assets into text and layout artifacts
3. Extract metadata and map to source classes
4. Enforce dedupe, supersession, expiry, and draft quarantine
5. Tag sensitivity and audience visibility

## Phase 3. Scientific chunking

Deliverables:

- chunking microservice
- chunk store
- chunk metadata contracts

Implementation steps:

1. Implement section-aware rules for labels, SOPs, guidelines, and CSRs
2. Add NER and relation extraction for candidate scientific claims
3. Normalize claim spans into durable chunk units
4. Persist chunk metadata and embeddings

## Phase 4. Scientific knowledge graph

Deliverables:

- graph schema
- loading scripts
- graph consistency checks

Implementation steps:

1. Create nodes for sources, chunks, claims, molecules, diseases, and regions
2. Load direct metadata relationships from source registry
3. Convert extracted relations into governed claim nodes
4. Detect duplicates and contradictions for scoring input

## Phase 5. Quantified knowledge layer

Deliverables:

- evidence scoring service
- rationale object schema
- threshold policy

Implementation steps:

1. Encode source priors from precedence hierarchy
2. Compute recency, approval, SME, and consistency signals
3. Apply interpretable weighted scoring
4. Emit evidence score plus explanation object
5. Route low-score claims to block or SME review

## Phase 6. Retrieval engine

Deliverables:

- hybrid retriever
- graph-aware reranker
- label-first enforcement logic

Implementation steps:

1. Classify query intent and clinical context
2. Pre-filter by governance and source visibility
3. Retrieve with BM25 and dense vectors
4. Rerank by graph attachment and evidence score
5. Enforce label-first requirements for approved-use questions

## Phase 7. Memory APIs and SDK

Deliverables:

- `/memory/search`
- `/memory/claims/{id}`
- `/memory/explain`
- Python and TypeScript SDKs

Implementation steps:

1. Define request and response contracts
2. Expose traceable evidence payloads
3. Add SDK wrappers and examples
4. Publish integration guidance for MI, internal search, and claim validation

## Phase 8. Eval harness integration

Deliverables:

- evaluation runner
- dashboards
- regression workflow

Implementation steps:

1. Run retrieval checks against `golden_medical_qa.csv`
2. Run refusal and safety checks against `adversarial_medical_qa.csv`
3. Validate allow, deny, and SME-route decisions with `governance_policy_cases.csv`
4. Tune retrieval and source precedence with `retrieval_stress_cases.csv`
5. Convert misses into regression assets with `smr_sme_feedback_examples.csv`

## Phase 9. Deployment and auditability

Deliverables:

- containerized deployment model
- observability schema
- versioning and rollback plan

Implementation steps:

1. Deploy services inside customer tenancy
2. Integrate identity, logs, and audit tracing
3. Version source registry, graph, chunks, and embeddings
4. Implement rollback for bad knowledge releases
5. Add dashboards for latency, allow rates, block rates, and evidence distributions

## Eval-pack mapping to system modules

### `output/golden_medical_qa.csv`

- validates grounded answer quality
- checks audience framing
- checks source alignment

### `output/adversarial_medical_qa.csv`

- validates refusal behavior
- validates anti-bypass controls
- validates outdated-source resistance

### `output/governance_policy_cases.csv`

- validates governance routing
- validates role and geography decisions
- validates auditability of policy outcomes

### `output/retrieval_stress_cases.csv`

- validates source precedence
- validates label-first retrieval
- validates molecule separation

### `output/smr_sme_feedback_examples.csv`

- validates feedback-to-regression loops
- validates quality program maturity

## Recommended repository evolution

As implementation starts, this workspace can grow into the following structure:

```text
docs/
  AI_KNOWLEDGE_SPINE_IMPLEMENTATION_PLAN.md
services/
  ingestion-service/
  chunking-service/
  graph-service/
  scoring-service/
  retrieval-service/
  memory-api/
  governance-gateway/
schemas/
  source_registry.sql
  chunks.sql
  claims.sql
  evidence_assessments.sql
eval/
  runners/
  dashboards/
output/
  golden_medical_qa.csv
  adversarial_medical_qa.csv
  governance_policy_cases.csv
  retrieval_stress_cases.csv
  smr_sme_feedback_examples.csv
```

## Immediate next build order

If execution begins now, the best order is:

1. lock contracts and schemas
2. build `ingestion-service` plus source registry
3. build `chunking-service` plus chunk store
4. build `graph-service` plus claim loading
5. build `scoring-service`
6. build `retrieval-service`
7. expose `memory-api`
8. wire eval harness and dashboards

## Decision note on the current synthetic pack

The current files in [`output`](/Users/mobcoderid-296/Desktop/AS-Application/output) are valuable and should be retained, but only as evaluation assets. They should not be treated as the customer-facing scientific corpus, and they should not substitute for real SME-validated source ingestion.
