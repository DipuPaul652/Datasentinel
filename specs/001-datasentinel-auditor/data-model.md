# Data Model: DataSentinel

**Date**: 2026-12-15

## Core Entities

### 1. Dataset
- **Attributes**:
  - `path`: `str` (source file path, read-only)
  - `format`: `str` (`csv` or `jsonl`)
  - `dataset_type`: `str` (`tabular` or `annotated`)
  - `row_count`: `int`
  - `column_names`: `List[str]`
  - `schema`: `Dict[str, str]`

### 2. QualityIssue
- **Attributes**:
  - `issue_id`: `str` (unique identifier)
  - `dimension`: `str` (`schema`, `missing_values`, `duplicates`, `outliers`, `class_imbalance`, `label_noise`, `annotator_disagreement`, `malformed_annotation`)
  - `severity`: `str` (`low`, `medium`, `high`, `critical`)
  - `target`: `str` (column name or sample index/ID)
  - `evidence`: `Dict[str, Any]` (concrete metrics, values, stats)
  - `explanation`: `str` (human-readable explanation)
  - `remediation`: `str` (actionable advice)

### 3. AuditReport
- **Attributes**:
  - `report_id`: `str`
  - `timestamp`: `str` (ISO format)
  - `dataset_summary`: `Dataset`
  - `overall_score`: `float` (0.0 to 100.0)
  - `dimension_scores`: `Dict[str, float]`
  - `issues`: `List[QualityIssue]`
  - `metadata`: `Dict[str, Any]` (random seed, version, config)
