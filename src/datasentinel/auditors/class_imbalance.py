"""Class imbalance detector for tabular data."""

import pandas as pd
import numpy as np
from typing import Any
from datasentinel.models import QualityIssue, Severity, AuditConfig
from datasentinel.auditors.base import TabularAuditor, AuditResult
from datasentinel.utils.logging import logger


class ClassImbalanceDetector(TabularAuditor):
    """Detect class imbalance in categorical target columns."""

    @property
    def dimension(self) -> str:
        return "class_imbalance"

    def audit(self, dataset: Any, data: pd.DataFrame) -> AuditResult:
        issues = []

        # Identify potential target columns (categorical with few unique values)
        target_candidates = self._identify_target_columns(data)

        for col in target_candidates:
            col_data = data[col].dropna()
            if len(col_data) == 0:
                continue

            value_counts = col_data.value_counts()
            unique_count = len(value_counts)

            # Skip if too many unique values (likely not a target)
            if unique_count > 20 or unique_count < 2:
                continue

            # Check minimum samples per class
            min_samples = value_counts.min()
            max_samples = value_counts.max()
            imbalance_ratio = max_samples / min_samples if min_samples > 0 else float('inf')

            # Calculate imbalance metrics
            total = len(col_data)
            proportions = value_counts / total
            entropy = -np.sum(proportions * np.log2(proportions + 1e-10))
            max_entropy = np.log2(unique_count)
            normalized_entropy = entropy / max_entropy if max_entropy > 0 else 0

            # Score based on entropy (100 = perfectly balanced)
            score = normalized_entropy * 100

            # Determine severity
            if imbalance_ratio >= 100:
                severity = Severity.CRITICAL
            elif imbalance_ratio >= 20:
                severity = Severity.HIGH
            elif imbalance_ratio >= 10:
                severity = Severity.MEDIUM
            elif imbalance_ratio >= 5:
                severity = Severity.LOW
            else:
                severity = Severity.LOW  # Still flag mild imbalance

            # Only flag if imbalanced
            if imbalance_ratio >= 2:
                issue = QualityIssue(
                    dimension=self.dimension,
                    severity=severity,
                    target=col,
                    evidence={
                        "class_distribution": value_counts.to_dict(),
                        "total_samples": int(total),
                        "num_classes": int(unique_count),
                        "min_samples_per_class": int(min_samples),
                        "max_samples_per_class": int(max_samples),
                        "imbalance_ratio": round(imbalance_ratio, 2),
                        "entropy": round(entropy, 4),
                        "normalized_entropy": round(normalized_entropy, 4),
                        "min_samples_threshold": self.config.min_samples_for_imbalance
                    },
                    explanation=(
                        f"Column '{col}' shows class imbalance: "
                        f"ratio of {imbalance_ratio:.1f}:1 between majority and minority classes "
                        f"(min class: {min_samples} samples, max class: {max_samples} samples). "
                        f"Severe imbalance can cause models to favor majority class."
                    ),
                    remediation=(
                        f"Consider resampling (SMOTE, random oversampling/undersampling), "
                        f"class weights in model training, or collecting more minority class samples. "
                        f"Use stratified splitting for train/test to maintain class ratios."
                    )
                )
                issues.append(issue)

        # Overall score: average of individual column scores, or 100 if no target candidates
        if issues:
            overall_score = np.mean([100 - (i.evidence.get("imbalance_ratio", 1) - 1) * 5 for i in issues])
            overall_score = max(0.0, min(100.0, overall_score))
        else:
            overall_score = 100.0

        logger.info(f"Class imbalance audit: {len(issues)} target columns flagged, score={overall_score:.1f}")
        return AuditResult(
            dimension=self.dimension,
            score=overall_score,
            issues=issues,
            metadata={
                "target_candidates_analyzed": len(target_candidates),
                "imbalanced_columns": len(issues)
            }
        )

    def _identify_target_columns(self, data: pd.DataFrame) -> list[str]:
        """Identify columns that are likely target/label columns."""
        candidates = []

        for col in data.columns:
            # Check if column is categorical or low-cardinality numeric
            unique_count = data[col].nunique()
            total_count = len(data[col].dropna())

            if total_count == 0:
                continue

            # Heuristics for target columns:
            # - Low cardinality (2-20 unique values)
            # - Categorical dtype or integer with few unique values
            # - Column name suggests target (target, label, class, y)
            col_lower = col.lower()
            name_suggests_target = any(kw in col_lower for kw in ['target', 'label', 'class', 'y_', '_y'])

            if unique_count >= 2 and unique_count <= 20:
                if data[col].dtype in ['object', 'category', 'bool']:
                    candidates.append(col)
                elif pd.api.types.is_integer_dtype(data[col]) and (name_suggests_target or unique_count <= 10):
                    candidates.append(col)

        return candidates