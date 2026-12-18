"""Tabular audit orchestrator engine."""

import pandas as pd
from typing import Any
from datasentinel.models import AuditConfig, Dataset, DatasetType, DatasetFormat, AuditReport
from datasentinel.ingestion.tabular_parser import TabularParser
from datasentinel.auditors.missing_schema import MissingValuesDetector, SchemaDriftDetector
from datasentinel.auditors.duplicates import DuplicateDetector
from datasentinel.auditors.outliers import OutlierDetector
from datasentinel.auditors.class_imbalance import ClassImbalanceDetector
from datasentinel.utils.config import set_global_seed
from datasentinel.utils.logging import logger


class TabularAuditEngine:
    """Orchestrates tabular dataset quality audit across all dimensions."""

    def __init__(self, config: AuditConfig):
        self.config = config
        set_global_seed(config.seed)

        # Initialize all detectors
        self.detectors = [
            MissingValuesDetector(config),
            SchemaDriftDetector(config),
            DuplicateDetector(config),
            OutlierDetector(config),
            ClassImbalanceDetector(config),
        ]

    def run_audit(self, file_path: str) -> AuditReport:
        """
        Run complete tabular audit on a file.

        Args:
            file_path: Path to CSV or JSONL file

        Returns:
            AuditReport with overall score, dimension scores, and all issues
        """
        logger.info(f"Starting tabular audit for: {file_path}")

        # Parse dataset (read-only, no mutation)
        parser = TabularParser()
        dataset, df = parser.parse(file_path)

        # Run all detectors
        all_issues = []
        dimension_scores = {}

        for detector in self.detectors:
            try:
                result = detector.audit(dataset, df)
                all_issues.extend(result.issues)
                dimension_scores[detector.dimension] = result.score
                logger.debug(f"Completed {detector.dimension}: score={result.score:.1f}, issues={len(result.issues)}")
            except Exception as e:
                logger.error(f"Detector {detector.dimension} failed: {e}")
                dimension_scores[detector.dimension] = 0.0

        # Calculate overall score (weighted average)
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
                "detectors_run": [d.dimension for d in self.detectors]
            }
        )

        logger.info(f"Tabular audit complete: overall_score={overall_score:.1f}, total_issues={len(all_issues)}")
        return report

    def _calculate_overall_score(self, dimension_scores: dict[str, float]) -> float:
        """Calculate weighted overall quality score."""
        if not dimension_scores:
            return 0.0

        # Weights for each dimension (can be configured)
        weights = {
            "missing_values": 0.25,
            "schema": 0.20,
            "duplicates": 0.15,
            "outliers": 0.20,
            "class_imbalance": 0.20,
        }

        total_weight = 0.0
        weighted_sum = 0.0

        for dim, score in dimension_scores.items():
            weight = weights.get(dim, 1.0 / len(dimension_scores))
            weighted_sum += score * weight
            total_weight += weight

        return weighted_sum / total_weight if total_weight > 0 else 0.0