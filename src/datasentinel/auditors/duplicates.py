"""Duplicate and near-duplicate row detector for tabular data."""

import pandas as pd
import numpy as np
from typing import Any
from datasentinel.models import QualityIssue, Severity, AuditConfig
from datasentinel.auditors.base import TabularAuditor, AuditResult
from datasentinel.utils.logging import logger


class DuplicateDetector(TabularAuditor):
    """Detect exact and near-duplicate rows in tabular data."""

    @property
    def dimension(self) -> str:
        return "duplicates"

    def audit(self, dataset: Any, data: pd.DataFrame) -> AuditResult:
        issues = []

        # Exact duplicates
        duplicate_mask = data.duplicated(keep=False)
        exact_duplicate_count = duplicate_mask.sum()

        if exact_duplicate_count > 0:
            # Get indices of duplicate rows (excluding first occurrence)
            dup_indices = data[duplicate_mask].index.tolist()

            issue = QualityIssue(
                dimension=self.dimension,
                severity=Severity.HIGH if exact_duplicate_count > len(data) * 0.1 else Severity.MEDIUM,
                target="rows",
                evidence={
                    "duplicate_count": int(exact_duplicate_count),
                    "total_rows": int(len(data)),
                    "duplicate_percentage": round((exact_duplicate_count / len(data)) * 100, 2),
                    "duplicate_indices": dup_indices[:100],  # Limit to first 100
                    "duplicate_type": "exact"
                },
                explanation=(
                    f"Found {exact_duplicate_count} exact duplicate rows "
                    f"({(exact_duplicate_count / len(data)) * 100:.1f}% of {len(data)} total rows). "
                    f"Exact duplicates can overrepresent certain samples during training."
                ),
                remediation=(
                    f"Remove exact duplicates using drop_duplicates() keeping first occurrence. "
                    f"Investigate data collection pipeline for deduplication issues."
                )
            )
            issues.append(issue)

        # Near-duplicates (high similarity on numeric columns)
        numeric_cols = data.select_dtypes(include=[np.number]).columns.tolist()
        if len(numeric_cols) >= 2 and len(data) > 1:
            near_dup_pairs = self._find_near_duplicates(data[numeric_cols])

            if near_dup_pairs:
                # Group near-duplicate rows
                near_dup_rows = set()
                for i, j, sim in near_dup_pairs:
                    near_dup_rows.add(i)
                    near_dup_rows.add(j)

                issue = QualityIssue(
                    dimension=self.dimension,
                    severity=Severity.MEDIUM,
                    target="rows",
                    evidence={
                        "near_duplicate_pair_count": len(near_dup_pairs),
                        "affected_row_count": len(near_dup_rows),
                        "total_rows": int(len(data)),
                        "similarity_threshold": self.config.duplicate_threshold,
                        "sample_pairs": near_dup_pairs[:20],
                        "duplicate_type": "near"
                    },
                    explanation=(
                        f"Found {len(near_dup_pairs)} near-duplicate row pairs "
                        f"(affecting {len(near_dup_rows)} unique rows) "
                        f"with similarity >= {self.config.duplicate_threshold:.0%} on numeric columns. "
                        f"Near-duplicates can indicate data leakage or measurement artifacts."
                    ),
                    remediation=(
                        f"Review near-duplicate pairs for data leakage risk. "
                        f"Consider deduplication if pairs represent same entity. "
                        f"Verify train/test splits don't contain near-duplicates across splits."
                    )
                )
                issues.append(issue)

        # Score calculation
        total_dup_rows = exact_duplicate_count
        if issues and len(issues) > 1 and issues[1].dimension == "duplicates":
            total_dup_rows += issues[1].evidence.get("affected_row_count", 0)

        dup_pct = (total_dup_rows / len(data)) * 100 if len(data) > 0 else 0
        score = max(0.0, 100.0 - (dup_pct * 5))  # Penalize more heavily for duplicates

        logger.info(f"Duplicate audit: {len(issues)} issues found, score={score:.1f}")
        return AuditResult(
            dimension=self.dimension,
            score=score,
            issues=issues,
            metadata={
                "exact_duplicate_count": int(exact_duplicate_count),
                "near_duplicate_pairs": len(near_dup_pairs) if 'near_dup_pairs' in locals() else 0
            }
        )

    def _find_near_duplicates(self, numeric_data: pd.DataFrame) -> list[tuple]:
        """
        Find near-duplicate rows using cosine similarity on normalized numeric data.

        Returns:
            List of (row_idx1, row_idx2, similarity) tuples
        """
        from sklearn.preprocessing import StandardScaler
        from sklearn.metrics.pairwise import cosine_similarity

        # Normalize data
        scaler = StandardScaler()
        try:
            normalized = scaler.fit_transform(numeric_data.fillna(0))
        except Exception:
            return []

        # Compute pairwise similarities (use sampling for large datasets)
        n = len(normalized)
        if n > 1000:
            # Sample for performance
            sample_idx = np.random.choice(n, 1000, replace=False)
            normalized = normalized[sample_idx]
            orig_indices = sample_idx
        else:
            orig_indices = np.arange(n)

        similarities = cosine_similarity(normalized)

        # Find pairs above threshold (excluding self-similarity)
        threshold = self.config.duplicate_threshold
        pairs = []

        for i in range(len(similarities)):
            for j in range(i + 1, len(similarities)):
                if similarities[i, j] >= threshold:
                    pairs.append((int(orig_indices[i]), int(orig_indices[j]), float(similarities[i, j])))

        # Sort by similarity descending
        pairs.sort(key=lambda x: x[2], reverse=True)
        return pairs