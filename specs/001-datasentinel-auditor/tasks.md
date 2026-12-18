# Tasks: DataSentinel: Explainable AI-Based Dataset Quality & Annotation Auditor

**Input**: Design documents from `/specs/001-datasentinel-auditor/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/cli-api-contract.md, quickstart.md

**Organization**: Tasks are grouped into setup, foundational, user story phases (P1, P2, P3), and polish/cross-cutting concerns to enable independent implementation and testing.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization and basic repository layout

- [X] T001 Create project directory structure for `src/datasentinel` and `tests/` per implementation plan in `plan.md`
- [X] T002 Initialize Python package configuration with `pyproject.toml` including dependencies (`pandas`, `numpy`, `pydantic`, `typer`, `jinja2`, `pytest`)
- [X] T003 [P] Configure linting and formatting tooling (ruff, mypy) in `pyproject.toml`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core data structures, audit engine protocols, error handling, and structured logging

- [X] T004 Create core data models in `src/datasentinel/models.py` referencing `Dataset.path`, `Dataset.format`, `Dataset.dataset_type`, `Dataset.row_count`, `QualityIssue.issue_id`, `QualityIssue.dimension`, `QualityIssue.severity`, `QualityIssue.evidence`, `QualityIssue.explanation`, `QualityIssue.remediation`, and `AuditReport.overall_score` from `data-model.md`
- [X] T005 [P] Implement base auditor interface and protocol in `src/datasentinel/auditors/base.py`
- [X] T006 [P] Configure logging and error handling infrastructure in `src/datasentinel/utils/logging.py`
- [X] T007 Setup configuration management and random seed utilities in `src/datasentinel/utils/config.py`

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - Tabular Dataset Quality Audit (Priority: P1) 🎯 MVP

**Goal**: Ingest CSV/JSONL tabular datasets and detect missing values, schema violations, duplicates/near-duplicates, outliers, and class imbalance with explainable output.

**Independent Test**: Execute tabular audit on test dataset with injected missing values and outliers; verify non-mutating report generation with evidence and remediation.

### Tests for User Story 1

- [X] T008 [P] [US1] Unit test for tabular parsers in `tests/unit/test_tabular_parser.py`
- [X] T009 [P] [US1] Unit test for tabular quality detectors in `tests/unit/test_tabular_detectors.py`
- [X] T010 [P] [US1] Integration test for tabular audit workflow in `tests/integration/test_tabular_audit.py`

### Implementation for User Story 1

- [X] T011 [P] [US1] Implement CSV/JSONL tabular dataset ingestion parser with chunking in `src/datasentinel/ingestion/tabular_parser.py`
- [X] T012 [P] [US1] Implement missing values and schema drift detector in `src/datasentinel/auditors/missing_schema.py`
- [X] T013 [P] [US1] Implement duplicate & near-duplicate row detector in `src/datasentinel/auditors/duplicates.py`
- [X] T014 [P] [US1] Implement Z-score & IQR numerical outlier detector in `src/datasentinel/auditors/outliers.py`
- [X] T015 [P] [US1] Implement class imbalance analyzer in `src/datasentinel/auditors/class_imbalance.py`
- [X] T016 [US1] Implement tabular audit orchestrator in `src/datasentinel/auditors/tabular_engine.py` (depends on T011-T015)

**Checkpoint**: User Story 1 (Tabular Dataset Audit MVP) fully functional and testable independently

---

## Phase 4: User Story 2 - Annotated Dataset Audit (Priority: P2)

**Goal**: Ingest annotated datasets (classification, text, bounding box) and audit label noise, inter-annotator agreement/disagreement, ambiguity, and malformed annotations.

**Independent Test**: Run audit on multi-annotator dataset with label noise; verify agreement scores (Cohen's/Fleiss' Kappa) and ambiguity flags.

### Tests for User Story 2

- [ ] T017 [P] [US2] Unit test for annotation parser in `tests/unit/test_annotation_parser.py`
- [ ] T018 [P] [US2] Unit test for annotation detectors in `tests/unit/test_annotation_detectors.py`
- [ ] T019 [P] [US2] Integration test for annotation audit workflow in `tests/integration/test_annotation_audit.py`

### Implementation for User Story 2

- [X] T020 [P] [US2] Implement annotation record parser for JSONL in `src/datasentinel/ingestion/annotation_parser.py`
- [X] T021 [P] [US2] Implement label noise and suspicious flip detector in `src/datasentinel/auditors/label_noise.py`
- [X] T022 [P] [US2] Implement inter-annotator agreement (Cohen's / Fleiss' Kappa) calculator in `src/datasentinel/auditors/annotator_agreement.py`
- [X] T023 [P] [US2] Implement malformed annotation validator in `src/datasentinel/auditors/malformed_annotations.py`
- [X] T024 [US2] Implement annotation audit orchestrator engine in `src/datasentinel/auditors/annotation_engine.py` (depends on T020-T023)

**Checkpoint**: User Story 2 fully functional and testable independently

---

## Phase 5: User Story 3 - Explainable Reports & Remediation Export (Priority: P3)

**Goal**: Build explainability/attribution engine to attach evidence and remediation guidance to every issue, and export multi-format reports (JSON, Markdown, HTML).

**Independent Test**: Verify that generated JSON, Markdown, and HTML reports match `contracts/cli-api-contract.md` and contain human-readable explanations and remediation advice without mutating raw dataset.

### Tests for User Story 3

- [X] T025 [P] [US3] Unit test for report exporters in `tests/unit/test_reporters.py`
- [X] T026 [P] [US3] Contract test for CLI and Python API in `tests/contract/test_cli_api.py`

### Implementation for User Story 3

- [X] T027 [P] [US3] Implement explainability & remediation attribution module in `src/datasentinel/explainability/attribution.py`
- [X] T028 [P] [US3] Implement JSON report generator in `src/datasentinel/reporting/json_reporter.py`
- [X] T029 [P] [US3] Implement Markdown report generator with Jinja2 templates in `src/datasentinel/reporting/markdown_reporter.py`
- [X] T030 [P] [US3] Implement HTML report generator with Jinja2 templates in `src/datasentinel/reporting/html_reporter.py`
- [X] T031 [US3] Expose programmatic Python API `datasentinel.audit()` in `src/datasentinel/api/main.py` per `contracts/cli-api-contract.md`
- [X] T032 [US3] Implement Typer CLI `datasentinel audit` command in `src/datasentinel/cli/main.py` per `contracts/cli-api-contract.md`

**Checkpoint**: All user stories complete and integrated

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Validation, documentation, and end-to-end verification

- [X] T033 [P] Add package README.md and inline documentation
- [X] T034 Execute end-to-end validation scenarios from `quickstart.md`
- [X] T035 Perform final verification against project constitution (safe execution, zero mutation, 100% explainable outputs)

---

## Dependencies & Execution Order

### Phase Dependencies
- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup
- **User Story 1 (Phase 3)**: Depends on Foundational
- **User Story 2 (Phase 4)**: Depends on Foundational
- **User Story 3 (Phase 5)**: Depends on US1 and US2 audit engines
- **Polish (Phase 6)**: Depends on all user stories

### Parallel Opportunities
- T003, T005, T006 can run in parallel in Phase 1 & 2
- T008, T009, T010, T011, T012, T013, T014, T015 can run in parallel in Phase 3
- T017, T018, T019, T020, T021, T022, T023 can run in parallel in Phase 4
- T025, T026, T027, T028, T029, T030 can run in parallel in Phase 5
