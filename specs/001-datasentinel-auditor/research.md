# Research: DataSentinel: Explainable AI-Based Dataset Quality & Annotation Auditor

**Date**: 2026-12-15

## Overview

This research document records architectural and library decisions for implementing DataSentinel, ensuring robust tabular and annotated dataset auditing with full explainability and zero in-place data mutation.

## Research Topics & Decisions

### 1. Ingestion & Schema Validation
- **Decision**: Use `pandas` for tabular data parsing (CSV, JSONL) and `pydantic` for configuration and schema validation structures.
- **Rationale**: Pandas provides robust out-of-the-box chunked reading (`chunksize`) for large files, handling missing columns and corrupted rows gracefully. Pydantic ensures strong type safety and validation for audit configurations.
- **Alternatives considered**: PyArrow / Polars (considered, but Pandas offers broader flexibility for custom anomaly detection heuristics and annotation metadata handling in v1).

### 2. Anomaly & Quality Detection
- **Decision**: Implement modular detector classes for tabular checks (missing values, schema drift, duplicates, Z-score/IQR outliers, class imbalance) and annotation checks (label noise, inter-annotator agreement Cohen's Kappa / Fleiss' Kappa, ambiguity scoring).
- **Rationale**: Modular detectors allow independent unit testing and clean separation of concerns.
- **Alternatives considered**: Monolithic auditing functions (rejected per constitution principle II).

### 3. Explainability & Evidence Attribution
- **Decision**: Standardize an `AuditIssue` data structure that bundles issue type, severity, concrete metric evidence (e.g., z-score value, exact duplicate row indices, annotator disagreement vote breakdown), human-readable explanation template, and actionable remediation advice.
- **Rationale**: Guarantees that no black-box scores are output without supporting evidence and remediation guidance.

### 4. Report Generation
- **Decision**: Use Jinja2 templates for Markdown and HTML reports, alongside structured JSON output.
- **Rationale**: Jinja2 provides powerful, clean templating for generating professional, human-readable reports across formats.

### 5. CLI & API Design
- **Decision**: Use `typer` for the command-line interface and expose clean Python functions for the programmatic API.
- **Rationale**: Typer provides intuitive, type-safe CLI creation with rich output formatting.
