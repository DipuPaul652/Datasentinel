"""Inter-annotator agreement calculator (Cohen's Kappa, Fleiss' Kappa)."""

import numpy as np
from typing import Any, List, Dict, Optional, Tuple
from datasentinel.models import QualityIssue, Severity, AuditConfig
from datasentinel.auditors.base import AnnotationAuditor, AuditResult
from datasentinel.utils.logging import logger


class AnnotatorAgreementCalculator:
    """
    Calculate inter-annotator agreement metrics.
    Supports Cohen's Kappa (2 annotators) and Fleiss' Kappa (>=2 annotators).
    """

    @staticmethod
    def cohen_kappa(annotations1: List[int], annotations2: List[int]) -> float:
        """
        Calculate Cohen's Kappa agreement between two annotators.

        Args:
            annotations1: List of labels from annotator 1
            annotations2: List of labels from annotator 2

        Returns:
            Kappa coefficient (1 = perfect agreement, 0 = chance, negative = worse than chance)
        """
        if len(annotations1) != len(annotations2):
            raise ValueError("Annotation lists must have the same length")

        n = len(annotations1)
        if n == 0:
            return 1.0  # Trivially perfect with no data

        # Get all unique labels
        all_labels = sorted(set(annotations1 + annotations2))
        num_labels = len(all_labels)

        # observed agreement
        agreement = sum(1 for a, b in zip(annotations1, annotations2) if a == b) / n

        # expected agreement by chance
        p1_counts = {}
        p2_counts = {}
        for label in annotations1:
            p1_counts[label] = p1_counts.get(label, 0) + 1
        for label in annotations2:
            p2_counts[label] = p2_counts.get(label, 0) + 1

        p1 = {label: count / n for label, count in p1_counts.items()}
        p2 = {label: count / n for label, count in p2_counts.items()}

        pe = sum(p1.get(label, 0) * p2.get(label, 0) for label in all_labels)

        # Avoid division by zero
        if pe == 1.0:
            return 1.0

        kappa = (agreement - pe) / (1 - pe)
        return max(min(kappa, 1.0), -1.0)  # Clamp to [-1, 1]

    @staticmethod
    def fleiss_kappa(all_annotations: List[List[int]], num_classes: Optional[int] = None) -> float:
        """
        Calculate Fleiss' Kappa for multiple annotators per item.

        Args:
            all_annotations: List where each element is a list of annotator labels for one item
            num_classes: Number of possible classes (auto-detected if None)

        Returns:
            Fleiss' Kappa coefficient
        """
        n = len(all_annotations)  # Number of items
        if n == 0:
            return 1.0

        m = max(len(rec) for rec in all_annotations)  # Number of annotators (assumed equal)
        if m < 2:
            return 1.0  # Trivial with <2 annotators

        k = num_classes if num_classes else max(max(rec) for rec in all_annotations) + 1

        # Calculate p_jc: proportion of annotators assigning code j to category c
        # n_jc = number of annotators who assigned category c to item j
        # p_jc = n_jc / m

        # Calculate p_c: proportion of all assignments that were category c
        total_assignments = n * m
        p_c = np.zeros(k)

        # For each item, count assignments per category
        for item_annotations in all_annotations:
            for label in item_annotations:
                if label < k:
                    p_c[label] += 1 / total_assignments

        # Calculate P_j: agreement of annotators within each item
        # P_j = (1 / (m * (m - 1))) * sum over all annotator pairs of agreement
        # Simplified: P_j = (m / (m - 1)) * (sum of (n_jc * (n_jc - 1)) / (m * (m - 1))) - actually let me use the standard formula

        # Standard Fleiss' Kappa calculation
        # P = (1/n) * sum over items of P_j
        # where P_j = (1 / (m * (m - 1))) * sum over all c of n_jc * (n_jc - 1)

        sum_n_jc_choose_2 = 0
        for item_annotations in all_annotations:
            # Count how many annotators chose each category for this item
            counts = {}
            for label in item_annotations:
                counts[label] = counts.get(label, 0) + 1
            for count in counts.values():
                sum_n_jc_choose_2 += count * (count - 1)

        # P = total proportion of agreeing pairs
        P = sum_n_jc_choose_2 / (n * m * (m - 1)) if m > 1 else 0

        # P_bar = average probability of each category across all assignments
        # P_bar = sum of p_c^2 for all categories c
        P_bar = float(np.sum(p_c ** 2))

        # Expected agreement by chance
        if P_bar == 1.0:
            return 1.0

        kappa = (P - P_bar) / (1 - P_bar)
        return max(min(kappa, 1.0), -1.0)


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

        # Group records by sample_id
        sample_records: Dict[str, List[Dict]] = {}
        for record in records:
            sample_id = record.get("sample_id", record.get("id", f"row_{records.index(record)}"))
            if sample_id not in sample_records:
                sample_records[sample_id] = []
            sample_records[sample_id].append(record)

        # For each sample, analyze across annotators
        for sample_id, annotator_records in sample_records.items():
            # Collect all labels for this sample
            all_labels = []
            annotator_labels: Dict[str, int] = {}  # annotator_id -> label

            for rec in annotator_records:
                label = rec.get(label_key)
                annotator = rec.get(annotator_key, "unknown")
                if label is not None:
                    all_labels.append(label)
                    annotator_labels[annotator] = label

            if len(all_labels) < 2:
                continue  # Need at least 2 annotator labels for agreement analysis

            # Calculate agreement using Fleiss' Kappa
            # Format: list of lists, where inner list = annotator labels for one item
            # Fleiss' kappa needs each item to have the same number of annotators
            # We'll handle variable numbers by using what we have

            unique_labels = sorted(set(all_labels))
            num_classes = len(unique_labels)

            # Build Fleiss' kappa input: for each item, list of annotator label assignments
            # Since we have one sample with multiple annotators:
            annotator_label_lists = [list(annotator_labels.values())]

            try:
                kappa = AnnotatorAgreementCalculator.fleiss_kappa(
                    annotator_label_lists, num_classes=num_classes
                )
            except Exception:
                kappa = 1.0  # fallback

            # Determine severity based on kappa value
            if kappa is None or np.isnan(kappa) or kappa == 1.0:
                severity = Severity.LOW  # Can't assess, assume low
            elif kappa >= 0.75:
                severity = Severity.LOW  # substantial agreement
            elif kappa >= 0.6:
                severity = Severity.LOW  # moderate agreement
            elif kappa >= 0.4:
                severity = Severity.MEDIUM  # fair agreement
            elif kappa >= 0.2:
                severity = Severity.HIGH  # slight agreement
            else:
                severity = Severity.CRITICAL  # poor agreement

            # Build evidence
            label_distribution = {}
            for label in unique_labels:
                label_distribution[label] = all_labels.count(label)

            # Find specific disagreements
            label_counts = {}
            for label in all_labels:
                label_counts[label] = label_counts.get(label, 0) + 1

            most_common_label = max(label_counts, key=label_counts.get)
            majority_count = label_counts[most_common_label]

            issue = QualityIssue(
                dimension=self.dimension,
                severity=severity,
                target=sample_id,
                evidence={
                    "fleiss_kappa": round(kappa, 4) if not (kappa is None or np.isnan(kappa)) else None,
                    "total_annotator_labels": len(all_labels),
                    "unique_labels": len(unique_labels),
                    "label_distribution": label_distribution,
                    "majority_label": str(most_common_label),
                    "majority_count": int(majority_count),
                    "agreement_category": self._categorize_agreement(kappa)
                },
                explanation=(
                    f"Inter-annotator agreement for sample '{sample_id}': Fleiss' Kappa = "
                    f"{kappa if not (kappa is None or np.isnan(kappa)) else 'N/A'} ({self._categorize_agreement(kappa)}). "
                    f"This measures consistency across annotators beyond chance agreement. "
                    f"Low kappa indicates ambiguity or unclear labeling instructions."
                ),
                remediation=(
                    f"Review annotation instructions and provide clearer definitions for each label. "
                    f"Consider additional annotator training. "
                    f"For kappa < 0.4: convene reviewer discussion to resolve ambiguities. "
                    f"For kappa >= 0.6: label definitions are sufficiently clear."
                )
            )
            issues.append(issue)

        # Score based on overall agreement
        if issues:
            kappa_values = []
            for i in issues:
                kappa_val = i.evidence.get("fleiss_kappa")
                if kappa_val is not None:
                    kappa_values.append(kappa_val)
            avg_kappa = np.mean(kappa_values) if kappa_values else 0
            score = max(0.0, min(100.0, (avg_kappa + 1) / 2 * 100))  # Transform [-1,1] to [0,100]
        else:
            score = 100.0

        logger.info(f"Agreement audit: {len(issues)} samples analyzed, score={score:.1f}")
        return AuditResult(
            dimension=self.dimension,
            score=score,
            issues=issues,
            metadata={
                "total_samples_analyzed": len(sample_records),
                "samples_with_agreement_issues": len(issues)
            }
        )

    @staticmethod
    def _categorize_agreement(kappa: Optional[float]) -> str:
        """Convert kappa value to human-readable category."""
        if kappa is None or np.isnan(kappa):
            return "cannot assess"
        elif kappa >= 0.75:
            return "substantial agreement"
        elif kappa >= 0.6:
            return "moderate agreement"
        elif kappa >= 0.4:
            return "fair agreement"
        elif kappa >= 0.2:
            return "slight agreement"
        else:
            return "poor agreement"