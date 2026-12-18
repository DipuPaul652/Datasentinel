"""Label noise and suspicious flip detector for annotated datasets."""

import numpy as np
from typing import Any, List, Dict
from datasentinel.models import QualityIssue, Severity, AuditConfig, DatasetType
from datasentinel.auditors.base import AnnotationAuditor, AuditResult
from datasentinel.utils.logging import logger


class LabelNoiseDetector(AnnotationAuditor):
    """Detect label noise and suspicious label flips in multi-annotator datasets."""

    @property
    def dimension(self) -> str:
        return "label_noise"

    def audit(
        self,
        dataset: Any,
        records: List[Dict[str, Any]]
    ) -> AuditResult:
        """
        Audit for label noise and suspicious flips.

        Args:
            dataset: Dataset metadata
            records: List of annotation records

        Returns:
            AuditResult with noise detection issues
        """
        issues = []
        annotator_key = "annotator_id"
        label_key = "label"

        # Group records by (sample_id, annotator)
        sample_annotator_pairs = {}
        for i, record in enumerate(records):
            sample_id = record.get("sample_id", record.get("id", f"row_{i}"))
            annotator = record.get(annotator_key, "unknown")
            label = record.get(label_key)

            key = (sample_id, annotator)
            if key not in sample_annotator_pairs:
                sample_annotator_pairs[key] = []
            sample_annotator_pairs[key].append((i, record))

        # For each sample, analyze across annotators
        sample_groups: Dict[str, List[Dict]] = {}
        for (sample_id, annotator), item_list in sample_annotator_pairs.items():
            key = sample_id
            if key not in sample_groups:
                sample_groups[key] = []
            sample_groups[key].extend(item_list)

        # Find samples with inconsistent labels across annotators
        for sample_id, annotator_records in sample_groups.items():
            labels = [r.get(label_key) for r in annotator_records if r.get(label_key) is not None]

            if len(labels) < 2:
                continue  # Need at least 2 annotators for disagreement analysis

            # Count label frequencies
            from collections import Counter
            label_counts = Counter(labels)
            most_common_label, most_common_count = label_counts.most_common(1)[0]
            second_most_common_count = label_counts.most_common(2)[1][1] if len(label_counts) > 1 else 0

            # Calculate disagreement metrics
            disagreement_rate = (len(labels) - most_common_count) / len(labels)
            uniqueness_score = most_common_count / len(labels) if labels else 0

            # Determine severity
            if disagreement_rate >= 0.5:
                severity = Severity.CRITICAL
            elif disagreement_rate >= 0.3:
                severity = Severity.HIGH
            elif disagreement_rate >= 0.15:
                severity = Severity.MEDIUM
            else:
                severity = Severity.LOW

            if disagreement_rate > 0 or uniqueness_score < 0.8:
                # Find specific annotator disagreements
                disagreeing_annotators = self._find_disagreements(annotator_records, labels)

                issue = QualityIssue(
                    dimension=self.dimension,
                    severity=severity,
                    target=sample_id,
                    evidence={
                        "total_annotators": len(labels),
                        "majority_label": str(most_common_label),
                        "majority_count": int(most_common_count),
                        "disagreement_rate": round(disagreement_rate, 3),
                        "uniqueness_score": round(uniqueness_score, 3),
                        "num_distinct_labels": len(label_counts),
                        "annotator_count_per_sample": {
                            str(r.get(annotator_key, "unknown")): len([rr for rr in annotator_records if rr.get(annotator_key) == r.get(annotator_key)])
                            for r in annotator_records
                        },
                        "label_distribution": dict(label_counts),
                        "suspicious_flips": self._detect_suspicious_flips(annotator_records, labels)
                    },
                    explanation=(
                        f"Sample '{sample_id}' shows label inconsistency across {len(labels)} annotator "
                        f"submissions. Majority label: '{most_common_label}' ({most_common_count}/{len(labels)} "
                        f"votes). Disagreement rate: {disagreement_rate:.1%}. "
                        f"This may indicate ambiguous data, poor annotation instructions, or label noise."
                    ),
                    remediation=(
                        f"Review annotation instructions for clarity. "
                        f"Consider annotator expertise weighting or consensus-based labeling. "
                        f"Flag for reviewer inspection if disagreement rate > 30%. "
                        f"Investigate whether label distribution is inherent to the data or annotation error."
                    )
                )
                issues.append(issue)

        # Score based on overall noise level
        if issues:
            avg_disagreement = np.mean([i.evidence.get("disagreement_rate", 0) for i in issues])
            score = max(0.0, 100.0 - (avg_disagreement * 100))
        else:
            score = 100.0

        logger.info(f"Label noise audit: {len(issues)} samples flagged, score={score:.1f}")
        return AuditResult(
            dimension=self.dimension,
            score=score,
            issues=issues,
            metadata={
                "total_samples_analyzed": len(sample_groups),
                "samples_with_disagreement": len(issues)
            }
        )

    def _find_disagreements(
        self,
        annotator_records: List[Dict],
        labels: List
    ) -> List[Dict[str, Any]]:
        """Find specific annotator pairs with label disagreements."""
        from collections import Counter

        disagreements = []
        label_counter = Counter(labels)
        majority_label = label_counter.most_common(1)[0][0]

        for i, rec1 in enumerate(annotator_records):
            for j, rec2 in enumerate(annotator_records):
                if i >= j:
                    continue
                if rec1.get("label") != rec2.get("label"):
                    disagreements.append({
                        "annotator_1": rec1.get("annotator_id", f"annotator_{i}"),
                        "annotator_2": rec2.get("annotator_id", f"annotator_{j}"),
                        "label_1": rec1.get("label"),
                        "label_2": rec2.get("label"),
                        "sample_id": rec1.get("sample_id", "unknown")
                    })

        return disagreements

    def _detect_suspicious_flips(
        self,
        annotator_records: List[Dict],
        labels: List
    ) -> List[Dict[str, Any]]:
        """Detect suspicious label flips or pattern anomalies."""
        from collections import Counter

        flips = []
        label_counter = Counter(labels)

        # Simple heuristic: if one label appears extremely rarely, flag it
        rare_labels = {lbl: count for lbl, count in label_counter.items() if count <= 1}

        if rare_labels:
            for rare_label in rare_labels:
                # Find the record with this rare label
                for rec in annotator_records:
                    if rec.get("label") == rare_label:
                        flips.append({
                            "label": rare_label,
                            "annotator_id": rec.get("annotator_id", "unknown"),
                            "rare_flag": True,
                            "reason": "Label appears only once across all annotators - may be error or unique case"
                        })
                        break

        return flips