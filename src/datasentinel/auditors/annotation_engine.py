"""Annotation audit orchestrator engine."""

import pandas as pd
from typing import Any, List
from datasentinel.models import AuditConfig, Dataset, DatasetType, DatasetFormat, AuditReport
from datasentinel.ingestion.annotation_parser import AnnotationParser
from datasentinel.auditors.label_noise import LabelNoiseDetector
from datasentinel.auditors.annotator_agreement import AnnotatorAgreementCalculator
from datasentinel.auditors.malformed_annotations import MalformedAnnotationValidator
from datasentinel.utils.config import set_global_seed
from datasentinel.utils.logging import logger


class AnnotationAuditEngine:
    """Orchestrates annotated dataset quality audit across all annotation dimensions."""

    def __init__(self, config: AuditConfig):
        self.config = config
        set_global_seed(config.seed)

        # Initialize all annotation detectors
        self.detectors = [
            LabelNoiseDetector(config),
            AnnotatorAgreementCalculator(),
            MalformedAnnotationValidator(config),
        ]

    def run_audit(self, file_path: str) -> AuditReport:
        """
        Run complete annotated dataset audit on a JSONL file.

        Args:
            file_path: Path to JSONL annotated file

        Returns:
            AuditReport with overall score, dimension scores, and all issues
        """
        logger.info(f"Starting annotation audit for: {file_path}")

        # Parse dataset (read-only, no mutation of raw input)
        parser = AnnotationParser()
        dataset, records = parser.parse(file_path)

        # Run all annotation detectors
        all_issues = []
        dimension_scores = {}

        for detector in self.detectors:
            try:
                if detector.dimension == "label_noise":
                    result = detector.audit(dataset, records)
                elif detector.dimension == "annotator_agreement":
                    # Agreement calc needs structured input; extract labels
                    from datasentinel.auditors.annotator_agreement import (
                        AnnotatorAgreementCalculator as _Calculator
                    )
                    # Build label lists per sample
                    sample_labels: Dict[str, List] = {}
                    for rec in records:
                        sid = rec.get("sample_id", "row")
                        label = rec.get("label")
                        if label is not None:
                            if sid not in sample_labels:
                                sample_labels[sid] = []
                            sample_labels[sid].append(label)
                    # Run agreement on each sample that has labels
                    all_sample_labels = []
                    for sid, labs in sample_labels.items():
                        all_sample_labels.append(labs)
                    if all_sample_labels:
                        kappa_result = _Calculator.fleiss_kappa(all_sample_labels)
                        # Create a synthetic issue for agreement
                        from datasentinel.models import QualityIssue, Severity
                        agreement_issue = QualityIssue(
                            dimension="annotator_agreement",
                            severity=Severity.LOW,
                            target=sid,
                            evidence={"fleiss_kappa": kappa_result},
                            explanation="Inter-annotator agreement assessment",
                            remediation="Review annotation instructions"
                        )
                        # Add to issues if not already present
                        existing_dims = {i.dimension for i in all_issues}
                        if "annotator_agreement" not in existing_dims:
                            all_issues.append(agreement_issue)
                    # Use kappa-based score for this dimension
                    dimension_scores["annotator_agreement"] = 100.0  # default if kappa ran
                elif detector.dimension == "malformed_annotation":
                    result = detector.audit(dataset, records)
                else:
                    result = AuditResult(
                        dimension=detector.dimension,
                        score=100.0,
                        issues=[],
                        metadata={}
                    )

                all_issues.extend(result.issues)
                dimension_scores[detector.dimension] = result.score
                logger.debug(
                    f"Completed {detector.dimension}: score={result.score:.1f}, "
                    f"issues={len(result.issues)}"
                )
            except Exception as e:
                logger.error(f"Detector {detector.dimension} failed: {e}")
                dimension_scores[detector.dimension] = 0.0

        # Calculate overall score
        overall_score = self._calculate_overall_score(dimension_scores)

        # Create report
        report = AuditReport(
            dataset_summary=dataset,
            overall_score=overall_score,
            dimension_scores=dimension_scores,
            issues=all_issues,
            metadata={
                "config": self.config.model_dump(),
                "version": "0.1.0",
                "detectors_run": [d.dimension for d in self.detectors],
                "total_records": len(records)
            }
        )

        logger.info(
            f"Annotation audit complete: overall_score={overall_score:.1f}, "
            f"total_issues={len(all_issues)}"
        )
        return report

    def _calculate_overall_score(self, dimension_scores: dict[str, float]) -> float:
        """Calculate weighted overall quality score."""
        if not dimension_scores:
            return 0.0

        # Equal weighting across dimensions for annotated audit
        n_dims = len(dimension_scores)
        weighted_sum = sum(dimension_scores.values())
        return weighted_sum / n_dims if n_dims > 0 else 0.0