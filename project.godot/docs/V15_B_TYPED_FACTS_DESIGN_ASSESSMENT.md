# V15-B — Typed Factual Claims: Design Assessment

> Design-only assessment. No implementation, migration, schema change, database change, or source-code change is authorized or performed by this document. V15-A is formally closed; V15-B is not implemented.

Architectural context: `docs/CANONICAL_KNOWLEDGE_MODEL_ASSESSMENT.md` and the v15 canonical entity foundation (entity lifecycle, controlled types, identifier namespaces, merge safeguards).

## A. Design Objective

Design a general-purpose typed factual claim system. The database represents facts about arbitrary entities without knowing which future questions will consume them. Facts, relationships, evidence, verification, and eligibility must be reusable across unrelated domains.

Illustrative tests (not requirements): a film's release date, runtime, language, budget, genre; a person directed a film; a studio produced a film; a fictional character appeared in a film. None of these may become a dedicated table, pipeline, or exception.

## B. Claim Model

### Facts vs. relationships
Two options were considered:

1. **One unified claim model** where facts and relationships are both "claims" with a subject, predicate, and object/value.
2. **Separate structures** (`fact_claims` + `knowledge_relationship_claims`) sharing a common evidence/verification/eligibility layer.

**Recommendation: separate structures with a common evidence and verification layer.** Facts assert values about one entity; relationships connect two entities. They differ in storage shape (typed value vs. endpoint pair), traversal, and qualifiers. Forcing them into one table complicates indexing, traversal, and value typing. Sharing evidence, verification, and eligibility policy tables avoids duplicating the claim lifecycle and provenance logic. This matches the R6.10.7 proposal.

### Core structures (conceptual)
- `property_definitions` (versioned): slug, name, description, value_kind, unit dimension, vocabulary, status.
- `fact_claims`: entity + property/version + qualifier_key + validity bounds + semantic_value_key + status + supersession.
- `fact_values`: one row per claim, typed columns selected by value_kind.
- `fact_qualifiers`: qualifier rows per claim.
- `knowledge_relationship_claims`: from/to entity + relationship type + qualifier_key + validity + status + supersession.
- `relationship_qualifiers`.
- `fact_evidence`, `relationship_evidence`, `entity_evidence`, `subject_membership_evidence` → shared `evidence` records.
- `fact_verification`, `relationship_verification` (or shared verification with typed joins).
- `decision_policies` (immutable versions) and evaluation history.

### Claim lifecycle
`proposed` → `asserted` → `disputed` / `superseded` / `retracted`. Qualifiers required before assertion; evidence linked; verification decided; eligibility evaluated separately.

## C. Typed Values

Initial value kinds (manageable, no unnecessary abstraction):
- text, integer, decimal, boolean, date, datetime, quantity, vocabulary, range, geo, entity_reference.

Rules:
- Type enforcement at the API and database CHECK level: exactly one value representation populated, matching `value_kind`.
- Null/missing: no row means `not_assessed` or `unknown` (must be distinguished, never implicit).
- Unknown vs not applicable vs verified_absent: explicit assessment states; absence of a row is not false.
- Negative claims: represented as `verified_absent` with evidence, not as a value.
- Numeric precision: decimal for arbitrary precision; quantity requires unit; range for intervals.
- Units: controlled unit registry; quantities require a unit dimension; conversion policy is unresolved (blocker).
- Multi-valued properties: separate claims with distinct qualifier/validity keys; `is_multi_valued` on the property definition.
- `entity_reference` value kind is an explicit exception (scalar reference), not a default; entity connections belong in relationships.

## D. Property Definitions

- Stable identity: `(slug, version)`; versioned and immutable once used by claims.
- Expected value kind, allowed subject entity types (`property_entity_targets`), unit dimension, vocabulary.
- Cardinality expressed via qualifier/validity keys and assessment, not a hard count.
- Factual vs descriptive vs relational: property_definitions are factual/descriptive; relationships are separate typed edges.
- Controlled vocabularies: `vocabularies` + `vocabulary_terms`, referenced by property.
- Deprecation: `status` field (active/deprecated/retracted); new version instead of mutation.
- New domains add property definitions and entity types, not schema changes.

## E. Qualifiers and Temporal Validity

- Qualifiers are typed, versioned definitions with their own value_kind and entity-type targets.
- Required qualifiers are declared via `property_qualifier_requirements` / `relationship_qualifier_requirements`.
- Qualifier rows become immutable once the parent claim is asserted.
- Temporal validity (`valid_from`/`valid_to`) is part of the claim's identity key, so claims with different periods are distinct.
- Conflicting claims can coexist when they differ in qualifiers or validity; conflicting claims with identical keys are rejected (semantic uniqueness).
- Qualifiers describe context (role, region, language, version, conditions); validity bounds describe time.

## F. Evidence and Verification

The v14 candidate-scoped evidence/verification cannot be reused unchanged. It must evolve to claim-level:

- Shared `evidence` records (source, URL, claim text, excerpt, type, dates, independence group, assessment).
- Typed join tables: `fact_evidence`, `relationship_evidence`, `entity_evidence`, `subject_membership_evidence`.
- Evidence supports/contradicts/supersedes/retracts a claim.
- `evidence_assessments` records review history, directness, independence, limitations.
- Verification is a separate decision (pending/accepted/rejected/needs_review) with policy/version, verifier, timestamp, explanation.
- Eligibility is a separate policy evaluation over claim status, evidence, verification, scope, and freshness. No universal numeric confidence threshold.
- Retraction and supersession preserve history; previously accepted claims become ineligible when superseded.
- Source updates create new evidence or new claims, never silently overwrite.

## G. Claim Identity, Duplicates and Conflicts

- Database-enforced uniqueness on canonical key components (entity, property/version, semantic value key, qualifier key, validity bounds).
- Application-enforced semantic canonicalization: API constructs `semantic_key`/`semantic_value_key`; callers cannot supply them. Sorts qualifiers, normalizes dates to UTC, canonical-unit check, fails explicitly on ambiguity.
- Duplicate observations attach evidence to one claim.
- Contradictory claims coexist as distinct claims with `disputed` status.
- Correction: supersede the previous claim (`superseded_by_id`), never overwrite.
- Retraction: mark `retracted`, preserve row.
- Historical values remain queryable in explicit historical mode.

## H. Retrieval and Downstream Independence

R6 exposes deterministic eligibility; R7 consumes it. Retrieval must support:
- Entity filters (type, lifecycle, subject membership).
- Property filters (predicate, typed value, qualifier, validity).
- Relationship traversal (outgoing/incoming, inverse presentation, symmetric).
- Set intersection/union, reverse traversal, cross-domain joins.
- Temporal filters, verification requirements, evidence summaries.
- Pool diagnostics (counts, distribution, unknown/not-assessed counts, completeness flags).

Questions, answer pools, rarity, and gameplay are downstream consumers and must not shape the knowledge schema or query contracts. Pool metrics are diagnostic, not gameplay rarity.

## I. Migration and Implementation Sequence

Staged, each gated by integrity/FK checks and tests:

1. **Stage A (required):** Property/qualifier definitions, vocabularies, units skeleton (dimension only; no conversion yet). Entity type targets. Decision policies table. Migration additive only.
2. **Stage B (required):** Fact claims + fact_values + fact_qualifiers. Typed value enforcement. Canonical-key function. Basic CRUD APIs.
3. **Stage C (required):** Relationship claims extension (typed relationship types, qualifiers, validity). Bidirectional traversal queries. Keep legacy `entity_relationships` intact.
4. **Stage D (required):** Evidence joins for facts/relationships, verification records, eligibility evaluation tables.
5. **Stage E (useful, deferrable):** Applicability/completeness assessments (claim, entity-profile, subject-scope layers).
6. **Stage F (deferrable):** Cross-unit conversion policy, entity-reference fact exception, recursive acquisition.
7. **Stage G (integration):** R7 retrieval APIs and pool diagnostics.

Dependencies: Stage B depends on A; C depends on A; D depends on B+C; E depends on B+C+D; F depends on A; G depends on all.

Risks: canonical-unit policy (blocker), production write API/concurrency (untested), migration rehearsal (not executed), subject definition ambiguity, merge interaction with claims (merged entity's claims must resolve to survivor — needs design).

Acceptance tests per stage: integrity/FK checks, row preservation, all value kinds valid/invalid, traversal queries, eligibility exclusions, rollback safety.

## J. Unresolved Decisions

1. **Fact/relationship unification vs separation** — Separate recommended; alternative unified claim model. Consequence: unified simplifies traversal but complicates typing and qualifiers. Blocks: Stage B/C.
2. **Canonical-unit registry and conversion policy** — unresolved; cross-unit dedup not tested. Blocks: Stage F (and quantity facts in Stage B if conversion needed).
3. **Subject definition** — deferred; meaning and responsibility not precisely defined. Blocks: Stage E.
4. **Entity-reference property exception** — whether allowed and under what rules. Blocks: property definitions using entity_reference.
5. **Completeness layering** — whether all three layers ship together or claim-assessment first. Recommendation: claim-assessment first.
6. **Eligibility policy granularity** — per claim type + subject, or global. Recommendation: per claim type + subject.
7. **Merge semantics with claims** — how a merged entity's facts/relationships resolve to the survivor. Needs design before implementation. Blocks: Stage B/C if merge is used.
8. **Production write API** — concurrency and transaction boundaries. Blocks: all stages.

## Restrictions

This is design only. No implementation, migration, schema change, database change, tests, or data acquisition is authorized. V15-A remains the only implemented milestone. Awaiting explicit approval before V15-B implementation.