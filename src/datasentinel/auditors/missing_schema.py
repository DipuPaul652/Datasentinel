"""Missing values and schema drift detectors for tabular data."""

import pandas as pd
import numpy as np
from typing import Any
from datasentinel.models import QualityIssue, Severity, AuditConfig
from datasentinel.auditors.base import TabularAuditor, AuditResult
from datasentinel.utils.logging import logger


class MissingValuesDetector(TabularAuditor):
    """Detect missing/null values in tabular data."""

    @property
    def dimension(self) -> str:
        return "missing_values"

    def audit(self, dataset: Any, data: pd.DataFrame) -> AuditResult:
        issues = []
        total_cells = data.size
        missing_cells = data.isna().sum().sum()

        if total_cells > 0:
            missing_pct = (missing_cells / total_cells) * 100
        else:
            missing_pct = 0.0

        # Score based on missing percentage (100 = no missing, 0 = all missing)
        score = max(0.0, 100.0 - missing_pct)

        for col in data.columns:
            missing_count = data[col].isna().sum()
            if missing_count > 0:
                missing_pct_col = (missing_count / len(data)) * 100

                if missing_pct_col >= 50:
                    severity = Severity.CRITICAL
                elif missing_pct_col >= 20:
                    severity = Severity.HIGH
                elif missing_pct_col >= 5:
                    severity = Severity.MEDIUM
                else:
                    severity = Severity.LOW

                issue = QualityIssue(
                    dimension=self.dimension,
                    severity=severity,
                    target=col,
                    evidence={
                        "missing_count": int(missing_count),
                        "total_count": int(len(data)),
                        "missing_percentage": round(missing_pct_col, 2),
                        "column_dtype": str(data[col].dtype)
                    },
                    explanation=(
                        f"Column '{col}' has {missing_count} missing values "
                        f"({missing_pct_col:.1f}% of {len(data)} rows). "
                        f"Missing data can bias model training and reduce statistical power."
                    ),
                    remediation=(
                        f"Consider imputation (mean/median/mode for numerical, mode for categorical), "
                        f"removing the column if >50% missing, or investigating data collection issues."
                    )
                )
                issues.append(issue)

        logger.info(f"Missing values audit: {len(issues)} columns flagged, score={score:.1f}")
        return AuditResult(
            dimension=self.dimension,
            score=score,
            issues=issues,
            metadata={"total_missing_cells": int(missing_cells), "total_cells": int(total_cells)}
        )


class SchemaDriftDetector(TabularAuditor):
    """Detect schema violations: missing expected columns, unexpected columns, type mismatches."""

    @property
    def dimension(self) -> str:
        return "schema"

    def audit(self, dataset: Any, data: pd.DataFrame) -> AuditResult:
        issues = []
        expected_schema = dataset.schema
        expected_cols = set(expected_schema.keys())
        actual_cols = set(data.columns)

        # Check for missing expected columns
        missing_cols = expected_cols - actual_cols
        for col in missing_cols:
            issue = QualityIssue(
                dimension=self.dimension,
                severity=Severity.HIGH,
                target=col,
                evidence={
                    "expected_type": expected_schema[col],
                    "actual_type": "MISSING",
                    "issue_type": "missing_column"
                },
                explanation=(
                    f"Expected column '{col}' (type: {expected_schema[col]}) is missing from the dataset. "
                    f"This may indicate data pipeline issues or schema evolution."
                ),
                remediation=(
                    f"Verify data source integrity. If column was renamed, update schema expectations. "
                    f"If column was dropped, assess impact on downstream models."
                )
            )
            issues.append(issue)

        # Check for unexpected columns
        extra_cols = actual_cols - expected_cols
        for col in extra_cols:
            issue = QualityIssue(
                dimension=self.dimension,
                severity=Severity.MEDIUM,
                target=col,
                evidence={
                    "expected_type": "NOT_EXPECTED",
                    "actual_type": str(data[col].dtype),
                    "issue_type": "extra_column"
                },
                explanation=(
                    f"Unexpected column '{col}' (type: {data[col].dtype}) found in dataset. "
                    f"This may indicate data leakage, pipeline changes, or metadata drift."
                ),
                remediation=(
                    f"Review if this column should be included in the schema. "
                    f"If intentional, update schema definition. If not, investigate source."
                )
            )
            issues.append(issue)

        # Check type mismatches for common columns
        common_cols = expected_cols & actual_cols
        for col in common_cols:
            expected_type = expected_schema[col]
            actual_type = str(data[col].dtype)

            # Simple type compatibility check
            type_compatible = self._check_type_compatibility(expected_type, actual_type)
            if not type_compatible:
                issue = QualityIssue(
                    dimension=self.dimension,
                    severity=Severity.MEDIUM,
                    target=col,
                    evidence={
                        "expected_type": expected_type,
                        "actual_type": actual_type,
                        "issue_type": "type_mismatch"
                    },
                    explanation=(
                        f"Column '{col}' has type mismatch: expected {expected_type}, got {actual_type}. "
                        f"This may cause errors in model training or feature engineering."
                    ),
                    remediation=(
                        f"Cast column to expected type during preprocessing, or update schema if type changed intentionally."
                    )
                )
                issues.append(issue)

        # Score: 100 if perfect match, reduced for each issue
        max_score = 100.0
        penalty_per_issue = 10.0
        score = max(0.0, max_score - (len(issues) * penalty_per_issue))

        logger.info(f"Schema drift audit: {len(issues)} issues found, score={score:.1f}")
        return AuditResult(
            dimension=self.dimension,
            score=score,
            issues=issues,
            metadata={
                "expected_columns": list(expected_cols),
                "actual_columns": list(actual_cols),
                "missing_columns": list(missing_cols),
                "extra_columns": list(extra_cols)
            }
        )

    def _check_type_compatibility(self, expected: str, actual: str) -> bool:
        """Check if actual dtype is compatible with expected type."""
        expected_lower = expected.lower()
        actual_lower = actual.lower()

        # Numeric types
        if expected_lower in ("int", "int64", "int32", "integer"):
            return actual_lower in ("int64", "int32", "int16", "int8", "float64", "float32")
        if expected_lower in ("float", "float64", "float32", "double"):
            return actual_lower in ("float64", "float32", "int64", "int32")
        if expected_lower in ("object", "string"):
            return actual_lower in ("object", "string")
        if expected_lower in ("bool", "boolean"):
            return actual_lower in ("bool", "boolean", "int64", "int32")

        return True  # Default to compatible if unknown