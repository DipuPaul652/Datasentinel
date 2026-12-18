"""Core data models for DataSentinel audit system."""

from enum import Enum
from typing import Any
from pydantic import BaseModel, Field
from datetime import datetime
import uuid


class DatasetType(str, Enum):
    """Type of dataset being audited."""
    TABULAR = "tabular"
    ANNOTATED = "annotated"


class DatasetFormat(str, Enum):
    """Supported input formats."""
    CSV = "csv"
    JSONL = "jsonl"


class Severity(str, Enum):
    """Issue severity levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Dataset(BaseModel):
    """Represents the input data source metadata."""
    path: str = Field(..., description="Source file path (read-only)")
    format: DatasetFormat = Field(..., description="File format")
    dataset_type: DatasetType = Field(..., description="Dataset category")
    row_count: int = Field(..., ge=0, description="Number of rows/records")
    column_names: list[str] = Field(default_factory=list, description="Column names")
    schema: dict[str, str] = Field(default_factory=dict, description="Column name to type mapping")


class QualityIssue(BaseModel):
    """Represents a flagged defect or anomaly with explainable evidence."""
    issue_id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="Unique identifier")
    dimension: str = Field(..., description="Audit dimension (e.g., schema, missing_values, duplicates, outliers, class_imbalance, label_noise, annotator_disagreement, malformed_annotation)")
    severity: Severity = Field(..., description="Issue severity level")
    target: str = Field(..., description="Column name or sample index/ID")
    evidence: dict[str, Any] = Field(default_factory=dict, description="Concrete metrics, values, statistics")
    explanation: str = Field(..., description="Human-readable explanation")
    remediation: str = Field(..., description="Actionable remediation advice")


class AuditReport(BaseModel):
    """Comprehensive audit results with scores and issues."""
    report_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat() + "Z")
    dataset_summary: Dataset
    overall_score: float = Field(..., ge=0.0, le=100.0, description="Overall quality score 0-100")
    dimension_scores: dict[str, float] = Field(default_factory=dict, description="Per-dimension scores 0-100")
    issues: list[QualityIssue] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict, description="Random seed, version, config metadata")


class AuditConfig(BaseModel):
    """Configuration for audit runs."""
    seed: int = Field(default=42, description="Random seed for reproducibility")
    outlier_method: str = Field(default="iqr", description="Outlier detection method: iqr or zscore")
    outlier_threshold: float = Field(default=1.5, description="IQR multiplier or Z-score threshold")
    duplicate_threshold: float = Field(default=0.95, description="Similarity threshold for near-duplicates")
    min_samples_for_imbalance: int = Field(default=10, description="Minimum samples per class")