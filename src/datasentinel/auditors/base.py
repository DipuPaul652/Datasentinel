"""Base auditor interface and protocol for DataSentinel."""

from abc import ABC, abstractmethod
from typing import Any
from dataclasses import dataclass

from datasentinel.models import Dataset, QualityIssue, AuditConfig


@dataclass
class AuditResult:
    """Result of a single audit dimension."""
    dimension: str
    score: float
    issues: list[QualityIssue]
    metadata: dict[str, Any]


class BaseAuditor(ABC):
    """Abstract base class for all audit detectors."""

    def __init__(self, config: AuditConfig):
        self.config = config

    @property
    @abstractmethod
    def dimension(self) -> str:
        """Unique identifier for this audit dimension."""
        pass

    @abstractmethod
    def audit(self, dataset: Dataset, data: Any) -> AuditResult:
        """
        Run the audit on the provided dataset and data.

        Args:
            dataset: Dataset metadata
            data: Parsed data (DataFrame, list of records, etc.)

        Returns:
            AuditResult with dimension score and flagged issues
        """
        pass


class TabularAuditor(BaseAuditor):
    """Base class for tabular data auditors."""

    @property
    def dataset_type(self) -> str:
        return "tabular"


class AnnotationAuditor(BaseAuditor):
    """Base class for annotated data auditors."""

    @property
    def dataset_type(self) -> str:
        return "annotated"