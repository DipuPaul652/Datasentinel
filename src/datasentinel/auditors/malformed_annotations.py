"""Malformed annotation validator for annotated datasets."""

import json
from typing import Any, List, Dict, Optional, Set
from datasentinel.models import QualityIssue, Severity, AuditConfig, DatasetType
from datasentinel.auditors.base import AnnotationAuditor, AuditResult
from datasentinel.utils.logging import logger


class MalformedAnnotationValidator(AnnotationAuditor):
    """Validate annotation records for structural and semantic correctness."""

    @property
    def dimension(self) -> str:
        return "malformed_annotation"

    def audit(
        self,
        dataset: Any,
        records: List[Dict[str, Any]]
    ) -> AuditResult:
        """
        Validate annotation records for malformed structure.

        Args:
            dataset: Dataset metadata
            records: List of annotation records (dicts)

        Returns:
            AuditResult with malformed annotation issues
        """
        issues = []
        annotator_key = "annotator_id"
        label_key = "label"
        sample_id_key = "sample_id"
        timestamp_key = "timestamp"

        # Track issues per record index
        for i, record in enumerate(records):
            record_issues = self._validate_single_record(record, i)

            for issue in record_issues:
                issue.target = str(record.get(sample_id_key, f"record_{i}"))
                issues.append(issue)

        # Score based on malformed rate
        if issues:
            malformed_rate = len(issues) / len(records) if len(records) > 0 else 0
            score = max(0.0, 100.0 - (malformed_rate * 100))
        else:
            score = 100.0

        logger.info(f"Malformed annotation audit: {len(issues)} issues in {len(records)} records, score={score:.1f}")
        return AuditResult(
            dimension=self.dimension,
            score=score,
            issues=issues,
            metadata={
                "total_records": len(records),
                "records_with_issues": len(set(i.target for i in issues)) if issues else 0,
                "malformed_rate": round(len(issues) / len(records), 3) if len(records) > 0 else 0
            }
        )

    def _validate_single_record(
        self,
        record: Dict[str, Any],
        record_idx: int
    ) -> List[QualityIssue]:
        """Validate a single annotation record and return list of issues."""
        issues = []

        # Check for required top-level fields
        required_fields = ["annotation_id", "annotator_id", "timestamp"]
        for field in required_fields:
            if field not in record or record[field] is None:
                issue = QualityIssue(
                    dimension=self.dimension,
                    severity=Severity.HIGH,
                    target=f"record_{record_idx}",
                    evidence={
                        "missing_field": field,
                        "record_index": record_idx
                    },
                    explanation=(
                        f"Required field '{field}' is missing or null in annotation record at index {record_idx}. "
                        f"All records must have annotation_id, annotator_id, and timestamp."
                    ),
                    remediation=(
                        f"Add the missing field '{field}' to the annotation record. "
                        f"Ensure all records follow the expected schema."
                    )
                )
                issues.append(issue)

        # Validate label field if present
        if "label" in record and record["label"] is not None:
            label = record["label"]
            if not isinstance(label, (str, int, float)):
                issue = QualityIssue(
                    dimension=self.dimension,
                    severity=Severity.MEDIUM,
                    target=f"record_{record_idx}",
                    evidence={
                        "field": "label",
                        "record_index": record_idx,
                        "actual_type": type(record["label"]).__name__,
                        "value": str(record["label"])[:100]
                    },
                    explanation=(
                        f"Field 'label' has invalid type {type(record['label']).__name__}. "
                        f"Label must be a string, integer, or number."
                    ),
                    remediation=(
                        f"Convert label to valid type (string or integer). "
                        f"Ensure label serialization/deserialization is consistent."
                    )
                )
                issues.append(issue)

        # Validate bbox field if present
        if "bbox" in record and record["bbox"] is not None:
            bbox = record["bbox"]
            bbox_issues = self._validate_bbox(bbox, record_idx)
            issues.extend(bbox_issues)

        # Validate text field if present
        if "text" in record and record["text"] is not None:
            text = record["text"]
            if not isinstance(text, str):
                issue = QualityIssue(
                    dimension=self.dimension,
                    severity=Severity.MEDIUM,
                    target=f"record_{record_idx}",
                    evidence={
                        "field": "text",
                        "record_index": record_idx,
                        "actual_type": type(record["text"]).__name__
                    },
                    explanation=(
                        f"Field 'text' has invalid type {type(record['text']).__name__}. "
                        f"Text must be a string."
                    ),
                    remediation=(
                        f"Convert text to string type. "
                        f"Ensure proper encoding if non-ASCII characters present."
                    )
                )
                issues.append(issue)

        # Validate structural consistency
        structural_issues = self._validate_structural_consistency(record, record_idx)
        issues.extend(structural_issues)

        return issues

    def _validate_bbox(self, bbox: Any, record_idx: int) -> List[QualityIssue]:
        """Validate bounding box format and values."""
        issues = []

        if not isinstance(bbox, (list, tuple)) or len(bbox) != 4:
            issues.append(QualityIssue(
                dimension=self.dimension,
                severity=Severity.HIGH,
                target=f"record_{record_idx}",
                evidence={
                    "field": "bbox",
                    "record_index": record_idx,
                    "issue": "invalid_format",
                    "expected": "list/tuple of 4 numbers [x_min, y_min, x_max, y_max]",
                    "received": type(bbox).__name__ if bbox else None
                },
                explanation=(
                    f"Bounding box has invalid format. Expected [x_min, y_min, x_max, y_max] "
                    f"but received {type(bbox).__name__ if bbox else 'None'}."
                ),
                remediation=(
                    f"Format bbox as [x_min, y_min, x_max, y_max] with coordinates "
                    f"in pixels or normalized [0, 1] range."
                )
            ))
            return issues

        # Validate bbox coordinate values
        try:
            x_min, y_min, x_max, y_max = map(float, bbox)

            # Check coordinate ordering
            if x_min >= x_max:
                issues.append(QualityIssue(
                    dimension=self.dimension,
                    severity=Severity.MEDIUM,
                    target=f"record_{record_idx}",
                    evidence={
                        "field": "bbox",
                        "record_index": record_idx,
                        "issue": "x_min >= x_max",
                        "values": {"x_min": x_min, "x_max": x_max}
                    },
                    explanation=(
                        f"Bounding box has x_min ({x_min}) >= x_max ({x_max}), "
                        f"which is geometrically invalid."
                    ),
                    remediation=(
                        f"Ensure x_min < x_max. Typical format: [x_min, y_min, x_max, y_max]."
                    )
                ))
            if y_min >= y_max:
                issues.append(QualityIssue(
                    dimension=self.dimension,
                    severity=Severity.MEDIUM,
                    target=f"record_{record_idx}",
                    evidence={
                        "field": "bbox",
                        "record_index": record_idx,
                        "issue": "y_min >= y_max",
                        "values": {"y_min": y_min, "y_max": y_max}
                    },
                    explanation=(
                        f"Bounding box has y_min ({y_min}) >= y_max ({y_max}), "
                        f"which is geometrically invalid."
                    ),
                    remediation=(
                        f"Ensure y_min < y_max. Typical format: [x_min, y_min, x_max, y_max]."
                    )
                ))

            # Check for negative or out-of-range coordinates (normalized)
            if x_min < 0 or x_max < 0 or y_min < 0 or y_max < 0:
                issues.append(QualityIssue(
                    dimension=self.dimension,
                    severity=Severity.LOW,
                    target=f"record_{record_idx}",
                    evidence={
                        "field": "bbox",
                        "record_index": record_idx,
                        "issue": "negative_coordinates",
                        "values": {"x_min": x_min, "y_min": y_min, "x_max": x_max, "y_max": y_max}
                    },
                    explanation=(
                        f"Bounding box contains negative coordinates: "
                        f"[{x_min}, {y_min}, {x_max}, {y_max}]."
                    ),
                    remediation=(
                        f"Use absolute values or normalized coordinates [0, 1]. "
                        f"If using pixel coordinates, ensure origin at top-left."
                    )
                ))

        except (ValueError, TypeError) as e:
            issues.append(QualityIssue(
                dimension=self.dimension,
                severity=Severity.HIGH,
                target=f"record_{record_idx}",
                evidence={
                    "field": "bbox",
                    "record_index": record_idx,
                    "issue": "parse_error",
                    "error": str(e)
                },
                explanation=(
                    f"Cannot parse bounding box coordinates: {e}. "
                    f"Expected four numeric values [x_min, y_min, x_max, y_max]."
                ),
                remediation=(
                    f"Fix bounding box format to four numeric values: [x_min, y_min, x_max, y_max]."
                )
            ))

        return issues

    def _validate_structural_consistency(
        self,
        record: Dict[str, Any],
        record_idx: int
    ) -> List[QualityIssue]:
        """Validate internal structural consistency of annotation record."""
        issues = []

        # Check that annotation_id is unique-ish (not empty string)
        ann_id = record.get("annotation_id", "")
        if not ann_id or ann_id.strip() == "":
            issues.append(QualityIssue(
                dimension=self.dimension,
                severity=Severity.HIGH,
                target=f"record_{record_idx}",
                evidence={
                    "field": "annotation_id",
                    "record_index": record_idx,
                    "issue": "empty_or_whitespace"
                },
                explanation=(
                    f"annotation_id is empty or whitespace-only in record at index {record_idx}. "
                    f"Must provide a non-empty unique identifier."
                ),
                remediation=(
                    f"Provide a valid annotation_id: a non-empty string UUID, "
                    f"incremental ID, or other unique identifier."
                )
            ))

        # Check timestamp validity
        ts = record.get("timestamp", "")
        if ts:
            # Basic timestamp format check
            if not isinstance(ts, str):
                issues.append(QualityIssue(
                    dimension=self.dimension,
                    severity=Severity.MEDIUM,
                    target=f"record_{record_idx}",
                    evidence={
                        "field": "timestamp",
                        "record_index": record_idx,
                        "issue": "non_string_type",
                        "actual_type": type(ts).__name__
                    },
                    explanation=(
                        f"timestamp field is not a string (type: {type(ts).__name__}). "
                        f"Expected ISO format string."
                    ),
                    remediation=(
                        f"Convert timestamp to ISO format string (e.g., '2024-01-15T10:30:00Z')."
                    )
                ))

        # Check for duplicate annotation_ids across records (basic check)
        # This is informational - full dedup would require comparing across all records

        return issues