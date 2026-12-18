# CLI & API Contract

**Date**: 2026-12-15

## Command Line Interface
- `datasentinel audit`
  - `--input` (required, Path): Path to raw tabular or annotated file
  - `--output` (required, Path): Output directory for reports
  - `--type` (required, `tabular` | `annotated`): Audit category
  - `--seed` (optional, int): Random seed for reproducibility

## Programmatic Python API
- `datasentinel.audit(input_path: Path, output_dir: Path, audit_type: str, seed: int = 42) -> AuditReport`
  - Returns `AuditReport` object
  - Writes reports to `output_dir`
