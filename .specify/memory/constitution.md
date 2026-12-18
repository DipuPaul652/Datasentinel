# DataSentinel Constitution
<!-- Explainable AI-Based Dataset Quality & Annotation Auditor -->

## Core Principles

### I. Explainability First
Every quality flag, anomaly score, or annotation issue must include human-readable explanations, feature/sample-level evidence, and actionable remediation suggestions. No black-box scores alone — always provide context and reasoning.

### II. Clean Modular Architecture
Keep ingestion/parsers, validation & quality checks, annotation audit engine, explainability/attribution module, reporting/export layer, and CLI/API/UI layers strictly separated. Avoid monolithic scripts or circular imports; keep functions small, typed, and single-purpose.

### III. Deterministic & Safe Execution
Make runs reproducible (fixed seeds where sampling/heuristics are used, clear config/version metadata). Never mutate the user's raw input dataset in-place; always write audited outputs and reports to separate output paths. Handle large files, malformed rows, missing columns, and edge cases gracefully with clear error messages instead of silent failures.

### IV. Testability, Observability & Documentation
Write unit and integration tests for core quality detectors, annotation metrics, and explainability outputs. Provide clear docstrings/comments on public interfaces and keep README/usage examples accurate as features evolve. Structured logging and observability are required for debugging and auditing.

### V. Scope Discipline & Incremental Delivery
Build working end-to-end vertical slices first (MVP → explainable reports → advanced detectors/UI) rather than over-engineering unused abstractions early. Each delivery must produce a functional, auditable output that can be independently verified.

---

## Section 2: Data Handling Requirements

### Data Ingestion Integrity
- All data ingestion modules must validate schema compliance before processing
- Malformed rows, missing columns, and incompatible data types must be rejected with descriptive error messages
- Large files must be streamed and processed in chunks with progress reporting
- No in-place modification of source datasets; all transformations produce new output artifacts

### Annotation Quality Standards
- Inter-annotator agreement must be quantified and reported for all labeled datasets
- Ambiguous or contradictory labels must be flagged with sample-level evidence and suggested resolutions
- Label noise detection must identify corrupted or inconsistent annotations with explainable rationale

---

## Section 3: Development Workflow

### Quality Gates
- All PRs must pass unit tests, integration tests, and explainability output validation before merge
- Code changes that affect quality scoring must include regression tests with known input/output expectations
- Documentation updates are required for any public API or CLI flag changes

### Versioning & Release
- Constitution version follows semantic versioning: MAJOR for backward-incompatible governance changes, MINOR for new principles or material expansions, PATCH for clarifications and typo fixes
- Each release must include a changelog summarizing principle additions, modifications, and deprecations
- backward compatibility must be explicitly noted when quality scoring logic changes

### Compliance Review
- Constitution amendments require documentation, approval, and a migration plan
- Changes must be verified against the existing codebase to ensure no regressions in auditing accuracy
- A compliance review must be conducted before any constitution version bump beyond patch

---

## Governance

**Version**: 1.0.0 | **Ratified**: 2026-12-15 | **Last Amended**: 2026-12-15

**Amendment Procedure**: 
- Proposed constitution amendments must be documented with rationale and impact assessment
- Amendments require review and approval by the project maintainer(s)
- A migration plan must be provided for any backward-incompatible changes

**Versioning Policy**: 
- MAJOR: Backward incompatible governance/principle removals or redefinitions
- MINOR: New principle/section added or materially expanded guidance  
- PATCH: Clarifications, wording, typo fixes, non-semantic refinements

**Compliance Review Expectations**: 
- All PRs/reviews must verify compliance with the constitution
- Complexity must be justified when introducing new dependencies or modules
- Use the guidance file at `.specify/memory/guidance.md` for runtime development guidance

**Sync Impact Report**: (temporary scratch material for human review of amendments, expected to be removed before commit)
- Version change: N/A (initial constitution)
- No modifications or additions/removals on initial commit

---