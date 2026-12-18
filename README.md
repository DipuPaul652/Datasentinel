# DataSentinel: Explainable AI-Based Dataset Quality & Annotation Auditor

> **Audit tabular and annotated datasets with full explainability, evidence, and actionable remediation advice.**

## Overview

DataSentinel is a modular Python library and CLI tool for auditing dataset quality before model training or evaluation. It supports both tabular (CSV/JSONL) and annotated (classification, text, bounding-box) datasets, providing human-readable explanations, sample-level evidence, and concrete remediation advice for every flagged issue — never black-box scores alone.

## Features

### Tabular Dataset Auditing
- **Missing Values**: Column-level detection with percentage and imputation guidance
- **Schema Drift**: Missing/unexpected columns, type mismatches with severity scoring
- **Duplicates**: Exact and near-duplicate row detection (cosine similarity)
- **Outliers**: Z-score and IQR methods with column-level evidence and winsorization advice
- **Class Imbalance**: Entropy-based imbalance ratio with SMOTE/class weight recommendations

### Annotated Dataset Auditing
- **Label Noise**: Inter-annotator disagreement rates and suspicious label flip detection
- **Inter-Annotator Agreement**: Cohen's Kappa (2 annotators) and Fleiss' Kappa (≥2 annotators)
- **Malformed Annotations**: Structural validation for labels, bounding boxes, text fields

### Explainable Reports
- **Multi-format output**: JSON (machine-readable), Markdown, HTML (human-readable)
- **Per-issue detail**: Type, severity, evidence, human-readable explanation, remediation
- **Overall & dimension scores**: Weighted quality scores with rationale
- **Zero mutation**: Raw input datasets are never modified in-place

### Reproducible & Safe
- Deterministic execution via fixed random seeds
- Configuration metadata included in every report
- Graceful error handling for large files, missing columns, corrupted rows

## Installation

```bash
pip install datasentinel
```

Or from source:
```bash
git clone <repo>
cd datasentinel
pip install -e .[dev]
```

## Quick Start

### CLI Usage

```bash
# Tabular dataset audit (CSV/JSONL)
datasentinel audit --input data.csv --output ./reports --type tabular

# Annotated dataset audit (JSONL)
datasentinel audit --input annotations.jsonl --output ./reports --type annotated

# Quick audit with auto-detection
datasentinel quick-audit --input data.csv
```

### Python API

```python
from datasentinel import audit, quick_audit

# Full control
report = audit(
    input_path="data.csv",
    output_dir="./reports",
    audit_type="tabular",
    seed=42
)

# Quick audit with auto-detection
report = quick_audit(input_path="data.csv", seed=42)

# Access results programmatically
print(f"Overall Score: {report.overall_score:.1f}/100")
for dim, score in report.dimension_scores.items():
    print(f"  {dim}: {score:.1f}")

for issue in report.issues:
    print(f"  [{issue.severity}] {issue.dimension}: {issue.explanation}")
    print(f"    Evidence: {issue.evidence}")
    print(f"    Remediation: {issue.remediation}")
```

## Report Formats

Each audit generates three files in the output directory:

| Format | File | Use Case |
|--------|------|----------|
| JSON | `audit_report.json` | Machine processing, pipelines, dashboards |
| Markdown | `audit_report.md` | Human review, documentation, notebooks |
| HTML | `audit_report.html` | Browser viewing, sharing, presentations |

### Sample JSON Output
```json
{
  "report_id": "uuid",
  "generated_at": "2024-01-15T10:30:00Z",
  "overall_score": 78.5,
  "dimension_scores": {
    "missing_values": 90.0,
    "schema": 85.0,
    "duplicates": 95.0,
    "outliers": 70.0,
    "class_imbalance": 80.0
  },
  "issues": [
    {
      "issue_id": "uuid",
      "dimension": "missing_values",
      "severity": "medium",
      "target": "feature_3",
      "evidence": {
        "missing_count": 8,
        "total_count": 250,
        "missing_percentage": 3.2
      },
      "explanation": "Column 'feature_3' has 8 missing values (3.2% of 250 rows).",
      "remediation": "Impute missing values using column median or mean."
    }
  ],
  "metadata": {
    "seed": 42,
    "version": "0.1.0",
    "detectors_run": [...]
  }
}
```

## Architecture

DataSentinel follows a clean modular architecture per the project constitution:

```
src/datasentinel/
├── ingestion/          # Parsers (CSV/JSONL tabular, JSONL annotated)
├── auditors/           # Quality & annotation detection engines
│   ├── tabular/        # Missing, schema, duplicates, outliers, imbalance
│   └── annotated/      # Label noise, agreement, malformed validation
├── explainability/     # Evidence & attribution module
├── reporting/          # JSON, Markdown, HTML generators
├── api/                # Programmatic Python API (audit(), quick_audit())
├── cli/                # Typer CLI (datasentinel audit)
└── utils/              # Config, logging, seed utilities
```

## Configuration

### AuditConfig Options
```python
from datasentinel import AuditConfig

config = AuditConfig(
    seed=42,                    # Random seed for reproducibility
    outlier_method="iqr",       # "iqr" or "zscore"
    outlier_threshold=1.5,      # IQR multiplier or Z-score threshold
    duplicate_threshold=0.95,   # Similarity threshold for near-duplicates
    min_samples_for_imbalance=10  # Minimum samples per class
)
```

### CLI Options
```
datasentinel audit --input <file> --output <dir> --type <tabular|annotated> --seed <int>
datasentinel quick-audit --input <file> --seed <int>
```

## Requirements

- Python 3.10+
- pandas ≥ 2.0
- numpy ≥ 1.24
- pydantic ≥ 2.5
- typer ≥ 0.9
- jinja2 ≥ 3.1
- scikit-learn ≥ 1.3 (for near-duplicate detection)
- scipy ≥ 1.11

## Testing

```bash
# Run all tests
pytest

# Run specific test suites
pytest tests/unit/
pytest tests/integration/
pytest tests/contract/

# With coverage
pytest --cov=datasentinel
```

## Constitution Compliance

DataSentinel is built on five core principles:

1. **Explainability First** — Every flagged issue includes evidence, explanation, and remediation
2. **Clean Modular Architecture** — Strict separation of ingestion, auditing, explainability, reporting, CLI/API
3. **Deterministic & Safe** — Fixed seeds, zero in-place mutation, graceful error handling
4. **Testability & Documentation** — Unit/integration/contract tests, clear docstrings, accurate examples
5. **Scope Discipline** — MVP-first vertical slices, incremental delivery

## License

MIT License — see LICENSE for details.