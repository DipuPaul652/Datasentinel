"""Unit tests for tabular quality detectors."""

import pytest
import pandas as pd
import numpy as np
from datasentinel.models import AuditConfig, Dataset, DatasetType, DatasetFormat
from datasentinel.auditors.missing_schema import MissingValuesDetector, SchemaDriftDetector
from datasentinel.auditors.duplicates import DuplicateDetector
from datasentinel.auditors.outliers import OutlierDetector
from datasentinel.auditors.class_imbalance import ClassImbalanceDetector


@pytest.fixture
def sample_tabular_dataset():
    """Create a sample tabular dataset for testing."""
    return Dataset(
        path="test.csv",
        format=DatasetFormat.CSV,
        dataset_type=DatasetType.TABULAR,
        row_count=10,
        column_names=["id", "feature1", "feature2", "target"],
        schema={"id": "int", "feature1": "float", "feature2": "float", "target": "int"}
    )


@pytest.fixture
def audit_config():
    """Create default audit config."""
    return AuditConfig(seed=42)


def test_missing_values_detector(sample_tabular_dataset, audit_config):
    """Test missing values detection."""
    df = pd.DataFrame({
        "id": [1, 2, 3, 4, 5],
        "feature1": [1.0, np.nan, 3.0, 4.0, 5.0],
        "feature2": [10.0, 20.0, np.nan, 40.0, 50.0],
        "target": [0, 1, 0, 1, 0]
    })

    detector = MissingValuesDetector(audit_config)
    result = detector.audit(sample_tabular_dataset, df)

    assert result.dimension == "missing_values"
    assert 0 <= result.score <= 100
    assert len(result.issues) == 2  # feature1 and feature2 have missing values
    for issue in result.issues:
        assert issue.dimension == "missing_values"
        assert issue.severity in ["low", "medium", "high", "critical"]
        assert issue.explanation
        assert issue.remediation


def test_schema_drift_detector(sample_tabular_dataset, audit_config):
    """Test schema drift detection."""
    # DataFrame with extra column and missing expected column
    df = pd.DataFrame({
        "id": [1, 2, 3],
        "feature1": [1.0, 2.0, 3.0],
        "extra_col": ["a", "b", "c"]  # unexpected column
        # missing feature2 and target
    })

    detector = SchemaDriftDetector(audit_config)
    result = detector.audit(sample_tabular_dataset, df)

    assert result.dimension == "schema"
    assert len(result.issues) >= 1  # missing columns should be flagged


def test_duplicate_detector(sample_tabular_dataset, audit_config):
    """Test duplicate row detection."""
    df = pd.DataFrame({
        "id": [1, 2, 2, 3, 4],
        "feature1": [1.0, 2.0, 2.0, 3.0, 4.0],
        "feature2": [10.0, 20.0, 20.0, 30.0, 40.0],
        "target": [0, 1, 1, 0, 1]
    })

    detector = DuplicateDetector(audit_config)
    result = detector.audit(sample_tabular_dataset, df)

    assert result.dimension == "duplicates"
    assert 0 <= result.score <= 100
    # Should detect at least one duplicate (row 2 appears twice)
    assert len(result.issues) >= 1


def test_outlier_detector_iqr(sample_tabular_dataset, audit_config):
    """Test IQR-based outlier detection."""
    df = pd.DataFrame({
        "id": list(range(1, 11)),
        "feature1": [10, 12, 11, 13, 12, 11, 10, 12, 11, 1000],  # 1000 is outlier
        "feature2": [5, 6, 5, 6, 5, 6, 5, 6, 5, 6],
        "target": [0, 1, 0, 1, 0, 1, 0, 1, 0, 1]
    })

    detector = OutlierDetector(audit_config)
    result = detector.audit(sample_tabular_dataset, df)

    assert result.dimension == "outliers"
    assert 0 <= result.score <= 100
    # Should flag the outlier in feature1
    outlier_issues = [i for i in result.issues if i.target == "feature1"]
    assert len(outlier_issues) >= 1


def test_class_imbalance_detector(sample_tabular_dataset, audit_config):
    """Test class imbalance detection."""
    df = pd.DataFrame({
        "id": list(range(1, 21)),
        "feature1": np.random.rand(20),
        "feature2": np.random.rand(20),
        "target": [0] * 18 + [1] * 2  # Highly imbalanced
    })

    detector = ClassImbalanceDetector(audit_config)
    result = detector.audit(sample_tabular_dataset, df)

    assert result.dimension == "class_imbalance"
    assert 0 <= result.score <= 100
    assert len(result.issues) >= 1
    issue = result.issues[0]
    assert issue.target == "target"
    assert "imbalance" in issue.explanation.lower()