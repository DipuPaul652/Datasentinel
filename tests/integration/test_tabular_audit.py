"""Integration tests for tabular audit workflow."""

import tempfile
import pytest
import pandas as pd
import numpy as np
from datasentinel.models import AuditConfig, DatasetType, DatasetFormat
from datasentinel.ingestion.tabular_parser import TabularParser
from datasentinel.auditors.tabular_engine import TabularAuditEngine


def test_tabular_audit_end_to_end():
    """Test full tabular audit workflow on sample data with known issues."""
    # Create test CSV with various issues
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("id,feature1,feature2,target\n")
        f.write("1,10.0,100.0,0\n")
        f.write("2,12.0,110.0,1\n")
        f.write("3,,120.0,0\n")  # missing feature1
        f.write("4,11.0,,1\n")   # missing feature2
        f.write("5,10.0,100.0,0\n")  # duplicate of row 1
        f.write("6,1000.0,150.0,1\n")  # outlier in feature1
        f.write("7,13.0,130.0,0\n")
        f.write("8,14.0,140.0,0\n")
        f.write("9,15.0,150.0,0\n")
        f.write("10,16.0,160.0,0\n")
        f.flush()

        config = AuditConfig(seed=42)
        engine = TabularAuditEngine(config)

        report = engine.run_audit(f.name)

        # Verify report structure
        assert report.dataset_summary.path == f.name
        assert report.dataset_summary.row_count == 10
        assert report.dataset_summary.dataset_type == DatasetType.TABULAR
        assert report.dataset_summary.format == DatasetFormat.CSV
        assert 0 <= report.overall_score <= 100

        # Verify dimensions present
        expected_dims = {"missing_values", "schema", "duplicates", "outliers", "class_imbalance"}
        assert set(report.dimension_scores.keys()) >= expected_dims

        # Verify issues found
        issue_dims = {issue.dimension for issue in report.issues}
        assert "missing_values" in issue_dims
        assert "duplicates" in issue_dims
        assert "outliers" in issue_dims
        assert "class_imbalance" in issue_dims

        # Verify each issue has explanation and remediation
        for issue in report.issues:
            assert issue.explanation, f"Missing explanation for {issue.issue_id}"
            assert issue.remediation, f"Missing remediation for {issue.issue_id}"
            assert issue.evidence, f"Missing evidence for {issue.issue_id}"
            assert issue.severity in ["low", "medium", "high", "critical"]


def test_tabular_audit_no_mutation():
    """Test that raw input file is not mutated during audit."""
    original_content = "id,value,target\n1,10.0,0\n2,20.0,1\n3,30.0,0\n"

    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write(original_content)
        f.flush()
        original_path = f.name

    config = AuditConfig(seed=42)
    engine = TabularAuditEngine(config)
    report = engine.run_audit(original_path)

    # Read file after audit
    with open(original_path, 'r') as f:
        after_content = f.read()

    assert after_content == original_content, "Raw input file was mutated during audit!"


def test_tabular_audit_deterministic():
    """Test that audit results are deterministic with same seed."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write("id,feature,target\n")
        for i in range(20):
            f.write(f"{i},{i*1.5},{i%2}\n")
        f.flush()

        config1 = AuditConfig(seed=42)
        config2 = AuditConfig(seed=42)

        engine1 = TabularAuditEngine(config1)
        engine2 = TabularAuditEngine(config2)

        report1 = engine1.run_audit(f.name)
        report2 = engine2.run_audit(f.name)

        assert report1.overall_score == report2.overall_score
        assert report1.dimension_scores == report2.dimension_scores
        assert len(report1.issues) == len(report2.issues)
        for i1, i2 in zip(report1.issues, report2.issues):
            # Note: issue_id is randomly generated (uuid4), so we don't test it
            assert i1.dimension == i2.dimension
            assert i1.severity == i2.severity
            assert i1.target == i2.target