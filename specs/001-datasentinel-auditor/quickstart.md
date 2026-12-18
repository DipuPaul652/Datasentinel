# Quickstart Validation Guide: DataSentinel

**Date**: 2026-12-15

## Validation Scenarios

### Scenario 1: Tabular Dataset Quality Audit
1. **Prerequisite**: Prepare a CSV file `data.csv` with simulated issues.
2. **Command**:
   ```bash
   datasentinel audit --input data.csv --output ./reports/ --type tabular
   ```
3. **Expected Outcome**: A directory `./reports/` containing `audit_report.json`, `audit_report.md`, and `audit_report.html` documenting detected quality issues with explainable evidence and remediation advice.

### Scenario 2: Annotated Dataset Audit
1. **Prerequisite**: Prepare a JSONL file `annotations.jsonl` with label noise/ambiguity.
2. **Command**:
   ```bash
   datasentinel audit --input annotations.jsonl --output ./reports/ --type annotated
   ```
3. **Expected Outcome**: A directory `./reports/` containing detailed audit reports flagging suspicious annotations, disagreement patterns, and inter-annotator agreement metrics.

## Key Artifacts
- **AuditReport Schema**: `data-model.md`
- **Cli API Contract**: `contracts/cli-api-contract.md`
