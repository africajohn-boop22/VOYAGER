# V15-B — Typed Factual Claims: Design Assessment (Revised)

> Design-only assessment. No implementation, migration, schema change, database change, or source-code change is authorized or performed by this document. V15-A is formally closed; V15-B is not implemented.

Architectural context: `docs/CANONICAL_KNOWLEDGE_MODEL_ASSESSMENT.md` and the v15 canonical entity foundation (entity lifecycle, controlled types, identifier namespaces, merge safeguards).

This revision addresses: claim identity vs. conflict scope, explicit negative claims vs. missing-data states, exact decimal representation, entity-merge retrieval semantics, valid vs. recorded time, evidence/verification/lifecycle separation, removal of subject dependencies from the initial foundation, and moving premature policy infrastructure out of Stage A.

## A. Design Objective

Design a general-purpose typed factual claim system. The database represents facts about arbitrary entities without knowing which future questions will consume them. Facts, relationships, evidence, verification, and eligibility must be reusable across unrelated domains.

Illustrative tests (not requirements): a film's release date, runtime, language, budget, genre; a person directed a film; a studio produced a film; a fictional character appeared in a film. None of these may become a dedicated table, pipeline, or exception.

## B. Claim Model

### Facts vs. relationships
Two options were considered:

1. **One unified claim model** where facts and relationships are both "claims" with a subject, predicate, and object/value.
2. **Separate structures** (`fact_claims` + `knowledge_relationship_claims`) sharing a common evidence/verification/eligibility layer.

**Recommendation: separate structures with a common evidence and verification layer.** Facts assert values about one entity; relationships connect two entities. They differ in storage shape (typed value vs. endpoint pair), traversal, and qualifiers. Forcing them into one table complicates indexing, traversal, and value typing. Sharing evidence, verification, and eligibility policy tables avoids duplicating the claim lifecycle and provenance logic. This matches the R6.10.7 proposal.

### Assertion identity vs. conflict scope
A claim has two distinct components:

- **Assertion identity:** identifies one specific assertion, including its value and polarity. It is the canonical key: entity + property/version + semantic value key + qualifier key + validity bounds. Two observations with the same assertion identity are the same claim; evidence attaches to it.
- **Conflict scope:** identifies the context in which competing assertions concern the same subject and property. It includes entity, property/version, relevant qualifiers, and validity context, but **excludes the asserted value**. Claims with identical conflict scopes but different values are detected as competing claims.

Duplicate observations attach evidence to an existing assertion. Competing assertions (same conflict scope, different value) are represented as distinct claims, each with its own assertion identity, linked through `disputed` status and (optionally) a shared conflict-scope key. Individual assertion histories are never merged or lost.

### Core structures (conceptual)
- `property_definitions` (versioned): slug, name, description, value_kind, unit dimension, vocabulary, status.
- `fact_claims`: entity + property/version + qualifier_key + validity bounds + semantic_value_key + assertion polarity + conflict_scope_key + status + supersession.
- `fact_values`: one row per claim, typed columns selected by value_kind.
- `fact_qualifiers`: qualifier rows per claim.
- `knowledge_relationship_claims`: from/to entity + relationship type + qualifier_key + validity + status + supersession.
- `relationship_qualifiers`.
- `fact_evidence`, `relationship_evidence`, `entity_evidence` → shared `evidence` records.
- `fact_verification`, `relationship_verification` (or shared verification with typed joins).

Subjects, subject memberships, and subject-scope evidence are **deferred** (see Section I). They do not appear in the initial foundation.

### Claim lifecycle
`proposed` → `asserted` → `disputed` / `superseded` / `retracted`. Qualifiers required before assertion; evidence linked; verification decided; eligibility evaluated separately.

## C. Typed Values

**Recommended initial value system (small, manageable):**
- text
- integer
- decimal
- boolean
- date
- datetime
- vocabulary (controlled term)

Deferred to later stages:
- quantity (requires unit registry and conversion policy)
- range, geo (require additional validation and indexing)
- entity_reference (explicit exception, not a default; entity connections belong in relationships)

### Exact decimal representation
SQLite has no native arbitrary-precision decimal type. `REAL` is IEEE-754 double and loses precision.

**Recommendation:** store decimal values as **canonical text** in `decimal_value` (repurposed as TEXT, or a dedicated `decimal_text` column), using a defined canonical form:
- No leading zeros except `0.x`.
- No trailing zeros beyond the last significant digit (scale normalized): `1.20` and `1.2` are equal.
- No exponent notation; fixed-point decimal string.
- Sign: `-` prefix only for negatives; no `+` prefix.

Equality and duplicate detection compare canonical text. Sorting and comparison occur in the application layer using Python's `Decimal` (or equivalent), not SQLite. Cross-value range queries on decimals are not supported at the SQL level in the initial foundation; they are deferred until a conversion policy exists.

If measurement precision is semantically significant (e.g., "1.20" vs "1.2"), store precision as a qualifier or a separate `precision` field on the fact value, not by preserving trailing zeros in the canonical form.

Numeric precision: decimal for arbitrary precision; integer for counts. Boolean stored as 0/1 with CHECK. Date as ISO-8601 calendar date (no timezone conversion). Datetime as ISO-8601 UTC (timezone conversion applied on input, not on calendar dates).

### Missing-data states
Explicitly distinguish:
- **Positive factual assertion:** a claim with a value, status `asserted`.
- **Explicit negative factual assertion:** a claim with polarity `negative`, supported by evidence (e.g., "this film was not released in 3D"). Stored as a claim with a polarity field, not as a value.
- **Verified absence:** established through an appropriately complete search or dataset; recorded as an assessment state, not a claim value.
- **Unknown:** assessment performed, no authoritative value found.
- **Not assessed:** no assessment performed yet.
- **Not applicable:** the property does not apply to this entity (profile declares irrelevance).
- **Disputed:** competing assertions with conflicting evidence.

A missing relationship or missing database row **cannot** automatically be interpreted as a negative fact. Absence of data is `unknown` or `not_assessed`, never `verified_absent` or an explicit negative, unless an assessment or evidence establishes it.

Polarity belongs to the assertion (positive/negative). Verification status, evidence assessment, and completeness states belong to the assessment layer, not the claim's value.

## D. Property Definitions

- Stable identity: `(slug, version)`; versioned and immutable once used by claims.
- Expected value kind, allowed subject entity types (`property_entity_targets`), unit dimension (nullable for non-quantity), vocabulary.
- Cardinality expressed via qualifier/validity keys and assessment, not a hard count.
- Factual vs descriptive vs relational: property_definitions are factual/descriptive; relationships are separate typed edges.
- Controlled vocabularies: `vocabularies` + `vocabulary_terms`, referenced by property.
- Deprecation: `status` field (active/deprecated/retracted); new version instead of mutation.
- New domains add property definitions and entity types, not schema changes.

## E. Qualifiers and Temporal Validity

- Qualifiers are typed, versioned definitions with their own value_kind and entity-type targets.
- Required qualifiers are declared via `property_qualifier_requirements` / `relationship_qualifier_requirements`.
- Qualifier rows become immutable once the parent claim is asserted.
- **Valid time vs. recorded time:** `valid_from`/`valid_to` describe when the fact holds in the world. `created_at`, `updated_at`, and evidence retrieval timestamps describe when the system learned or recorded it. These must never be conflated; a claim recorded today can assert a fact valid in 1990.
- Date normalization: ISO-8601 calendar dates are not timezone-converted. Datetimes are normalized to UTC on input.
- Conflicting claims can coexist when they differ in qualifiers or validity; conflicting claims with identical conflict scopes are rejected (semantic uniqueness).
- Qualifiers describe context (role, region, language, version, conditions); validity bounds describe time.

## F. Evidence and Verification

The v14 candidate-scoped evidence/verification cannot be reused unchanged. It must evolve to claim-level:

- Shared `evidence` records (source, URL, claim text, excerpt, type, dates, independence group, assessment).
- Typed join tables: `fact_evidence`, `relationship_evidence`, `entity_evidence`.
- Evidence supports/contradicts/supersedes/retracts a claim.
- `evidence_assessments` records review history, directness, independence, limitations.
- **Lifecycle separation:** claim lifecycle (proposed/asserted/disputed/superseded/retracted) is distinct from evidence assessment (descriptive: availability, source class, corroboration), verification decision (pending/accepted/rejected/needs_review with policy/version/verifier/timestamp), and eligibility decision (policy-driven, separate from verification acceptance).
- Verification does not imply eligibility; eligibility does not imply truth.
- **Supersession and retraction are explicit claim lifecycle operations**, not implicit consequences of evidence. Evidence informs but does not perform them.
- **Assertion vs. verification:** A claim is *asserted* when it is stated as true in the knowledge base (status `asserted`). *Verification* is a separate decision process that evaluates the claim against evidence and policy, producing an outcome. A claim can be asserted but unverified, or verified as accepted/rejected.
- Retraction and supersession preserve history; previously accepted claims become ineligible when superseded.
- Source updates create new evidence or new claims, never silently overwrite.

## G. Claim Identity, Duplicates and Conflicts

- Database-enforced uniqueness on canonical key components (entity, property/version, semantic value key, qualifier key, validity bounds).
- Application-enforced semantic canonicalization: API constructs `semantic_key`/`semantic_value_key`/`conflict_scope_key`; callers cannot supply them. Sorts qualifiers, normalizes dates to UTC, canonical-unit check, fails explicitly on ambiguity.
- Duplicate observations attach evidence to one claim.
- Contradictory claims coexist as distinct claims with `disputed` status.
- Correction: supersede the previous claim (`superseded_by_id`), never overwrite.
- Retraction: mark `retracted`, preserve row.
- Historical values remain queryable in explicit historical mode.

### Entity-merge interaction with claims
When an entity is merged, its claims must resolve to the canonical survivor. Two options:

1. **Rewrite claim subjects** to the survivor (loses provenance of original assertion).
2. **Keep claims on the source entity** and resolve through `merged_to_entity_id` at query time (preserves identity, but complicates retrieval).

**Recommendation:** keep claims on the original entity and resolve through the merge chain at query time, mirroring `resolve_canonical_entity`. This preserves history and avoids rewriting claim IDs. Duplicate claims discovered after merge are **grouped during retrieval** (not silently merged or deleted); explicit reconciliation is deferred to a later operation if needed. Evidence attached to claims that become duplicates after canonical resolution is preserved and attributed to the original claim. Conflicting claims exposed by a merge remain as distinct claims with `disputed` status. Conflict-scope calculation uses canonical entity identity (resolved through the merge chain). Deterministic handling of merge chains and invalid/circular chains is required (reuse `resolve_canonical_entity` logic). This needs explicit design before implementation.

## H. Retrieval and Downstream Independence

R6 exposes deterministic eligibility; R7 consumes it. Retrieval must support:
- Entity filters (type, lifecycle).
- Property filters (predicate, typed value, qualifier, validity).
- Relationship traversal (outgoing/incoming, inverse presentation, symmetric).
- Set intersection/union, reverse traversal, cross-domain joins.
- Temporal filters, verification requirements, evidence summaries.
- Pool diagnostics (counts, distribution, unknown/not-assessed counts, completeness flags).

Questions, answer pools, rarity, and gameplay are downstream consumers and must not shape the knowledge schema or query contracts. Pool metrics are diagnostic, not gameplay rarity.

Subjects and completeness are **not** part of the initial retrieval contract; they are deferred.

## I. Migration and Implementation Sequence

Staged, each gated by integrity/FK checks and tests:

1. **Stage A (required, minimal):** Property/qualifier definitions, vocabularies. Entity type targets. Migration additive only. **No decision policies, no subjects, no completeness, no unit conversion, no policy infrastructure.**
2. **Stage B (required):** Fact claims + fact_values + fact_qualifiers. Typed value enforcement. Canonical-key function (including conflict_scope_key). Basic CRUD APIs.
3. **Stage C (required):** Relationship claims extension (typed relationship types, qualifiers, validity). Bidirectional traversal queries. Keep legacy `entity_relationships` intact.
4. **Stage D (required):** Evidence joins for facts/relationships, verification records, eligibility evaluation tables, decision policies.
5. **Stage E (deferrable):** Applicability/completeness assessments (claim layer first; entity-profile and subject-scope later).
6. **Stage F (deferrable):** Cross-unit conversion policy, entity-reference fact exception, recursive acquisition, subjects.
7. **Stage G (integration):** R7 retrieval APIs and pool diagnostics.

**Minimum retrieval capability (Stages A–D):** property filters, typed values, relationship traversal, inverse presentation, temporal filters, verification requirements, evidence summaries, set operations. Optional (Stages E–G): completeness flags, subject filters, pool diagnostics, advanced cross-domain joins.

Dependencies: Stage B depends on A; C depends on A; D depends on B+C; E depends on B+C+D; F depends on A; G depends on all.

Risks: canonical-unit policy (blocker for quantity facts), production write API/concurrency (untested), migration rehearsal (not executed), merge interaction with claims (needs design), subject definition ambiguity (deferred).

Acceptance tests per stage: integrity/FK checks, row preservation, all value kinds valid/invalid, traversal queries, eligibility exclusions, rollback safety.

## J. Unresolved Decisions

1. **Fact/relationship unification vs separation** — Separate recommended. Consequence: unified simplifies traversal but complicates typing and qualifiers. Blocks: Stage B/C.
2. **Canonical-unit registry and conversion policy** — unresolved; cross-unit dedup not tested. Blocks: quantity facts in Stage B and Stage F.
3. **Entity-reference property exception** — whether allowed and under what rules. Blocks: property definitions using entity_reference.
4. **Completeness layering** — whether all three layers ship together or claim-assessment first. Recommendation: claim-assessment first. Blocks: Stage E.
5. **Eligibility policy granularity** — per claim type, or per claim type + subject. Recommendation: per claim type initially (subjects deferred). Blocks: Stage D.
6. **Merge semantics with claims** — how a merged entity's facts/relationships resolve to the survivor. Needs design before implementation. Blocks: Stage B/C if merge is used.
7. **Production write API** — concurrency and transaction boundaries. Blocks: all stages.
8. **Subject definition** — deferred; meaning and responsibility not precisely defined. Does not block Stages A–D.
9. **Assertion polarity storage** — whether polarity is a column on the claim or a separate structure. Recommendation: column on the claim. Blocks: Stage B.
10. **Decimal canonicalization** — whether scale is normalized or preserved. Recommendation: normalized by default, precision stored separately if needed. Blocks: Stage B.

## Restrictions

This is design only. No implementation, migration, schema change, database change, tests, or data acquisition is authorized. V15-A remains the only implemented milestone. Awaiting explicit approval before V15-B implementation.