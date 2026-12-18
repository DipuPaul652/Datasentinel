"""Annotation record parser for JSONL format."""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from datasentinel.models import Dataset, DatasetFormat, DatasetType
from datasentinel.utils.logging import logger


class AnnotationParser:
    """
    Parser for annotated dataset JSONL files.
    Supports classification, text, and bounding-box annotation records.
    """

    def __init__(self, validate_schema: bool = True):
        """
        Initialize parser.

        Args:
            validate_schema: Whether to validate expected fields per annotation type
        """
        self.validate_schema = validate_schema

    def parse(self, file_path: str) -> Tuple[Dataset, List[Dict[str, Any]]]:
        """
        Parse an annotated JSONL file and return dataset metadata and records.

        Args:
            file_path: Path to JSONL file

        Returns:
            Tuple of (Dataset metadata, list of annotation records)

        Raises:
            ValueError: If file format is unsupported or records are malformed
        """
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        if path.suffix.lower() != ".jsonl":
            raise ValueError(f"Unsupported format: {path.suffix}. Supported: .jsonl")

        records = []
        with open(path, 'r') as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                    records.append(record)
                except json.JSONDecodeError as e:
                    raise ValueError(f"Invalid JSON at line {line_num}: {e}")

        # Determine format from first valid record if schema validation
        if self.validate_schema and records:
            self._validate_record_schema(records[0])

        dataset = Dataset(
            path=str(path.absolute()),
            format=DatasetFormat.JSONL,
            dataset_type=DatasetType.ANNOTATED,
            row_count=len(records),
            column_names=["annotations"],
            schema={}
        )

        logger.info(f"Parsed annotated JSONL file: {dataset.row_count} records")
        return dataset, records

    def _validate_record_schema(self, record: Dict[str, Any]) -> None:
        """Validate that a record has expected annotation fields."""
        # Check for required annotation fields
        required_top_level = ["annotation_id", "annotator_id", "timestamp"]
        for field in required_top_level:
            if field not in record:
                logger.warning(f"Missing top-level field '{field}' in annotation record")

        # Check for label/annotation data
        if "label" not in record and "bbox" not in record and "text" not in record:
            logger.warning("No label/bbox/text field found in annotation record")

    def parse_batch(self, file_path: str, batch_size: int = 100) -> List[List[Dict[str, Any]]]:
        """
        Parse JSONL file in batches.

        Args:
            file_path: Path to JSONL file
            batch_size: Number of records per batch

        Returns:
            List of record batches
        """
        records = self.parse(file_path)[1]
        return [records[i:i + batch_size] for i in range(0, len(records), batch_size)]


def parse_annotation(file_path: str, validate_schema: bool = True) -> Tuple[Dataset, List[Dict[str, Any]]]:
    """
    Convenience function to parse annotated data.

    Args:
        file_path: Path to JSONL file
        validate_schema: Whether to validate expected fields

    Returns:
        Tuple of (Dataset metadata, list of annotation records)
    """
    parser = AnnotationParser(validate_schema=validate_schema)
    return parser.parse(file_path)