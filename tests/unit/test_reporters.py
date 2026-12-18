"""Unit tests for report exporters."""

import tempfile
import pytest
import json
from pathlib import Path
from datasentinel.models import AuditReport, Dataset, QualityIssue, Severity
from datasentinel.reporting.json_reporter import JSONReportGenerator
from datasentinel.reporting.markdown_reporter import MarkdownReportGenerator
from datasentinel.reporting.html_reporter import HTMLReportGenerator


def test_json_report_generator():
    """Test JSON report generation from AuditReport."""
    # Create a minimal report
    report = AuditReport(
        dataset_summary=Dataset(
            path="test.csv",
            format="csv",
            dataset_type="tabular",
            row_count=5,
            column_names=["feature", "target"],
            schema={"feature": "float", "target": "int"}
        ),
        overall_score=78.5,
        dimension_scores={"missing_values": 90.0, "schema": 85.0, "duplicates": 95.0, "outliers": 70.0, "class_imbalance": 80.0},
        issues=[
            QualityIssue(
                issue_id="T001",
                dimension="missing_values",
                severity="medium",
                target="feature",
                evidence={"missing_count": 2, "total_count": 25, "missing_percentage": 8.0},
                explanation="Column 'feature' has 2 missing values (8.0% of 25 rows).",
                remediation="Impute missing values using column median."
            )
        ],
        metadata={"seed": 42, "version": "0.1.0"}
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        output_path = f"{tmpdir}/test_report.json"
        result_path = JSONReportGenerator.generate(report, output_path)

        assert result_path == output_path
        assert Path(result_path).exists()

        with open(result_path, 'r') as f:
            data = json.load(f)

        assert "report_id" in data
        assert "overall_score" in data
        assert "dimension_scores" in data
        assert "issues" in data
        assert data["overall_score"] == 78.5


def test_markdown_report_generator():
    """Test Markdown report generation from AuditReport."""
    from datasentinel.reporting.markdown_reporter import MarkdownReportGenerator

    report = AuditReport(
        dataset_summary=Dataset(
            path="test.jsonl",
            format="jsonl",
            dataset_type="annotated",
            row_count=10,
            column_names=["annotations"],
            schema={}
        ),
        overall_score=85.0,
        dimension_scores={},
        issues=[],
        metadata={}
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        output_path = f"{tmpdir}/test_report.md"
        result_path = MarkdownReportGenerator.generate(report, output_path)

        assert Path(result_path).exists()

        with open(result_path, 'r') as f:
            content = f.read()

        assert "# DataSentinel Audit Report" in content
        assert "Overall Quality Score" in content


def test_html_report_generator():
    """Test HTML report generation from AuditReport."""
    from datasentinel.reporting.html_reporter import HTMLReportGenerator

    report = AuditReport(
        dataset_summary=Dataset(
            path="data.csv",
            format="csv",
            dataset_type="tabular",
            row_count=100,
            column_names=["col1", "col2"],
            schema={"col1": "float", "col2": "int"}
        ),
        overall_score=92.3,
        dimension_scores={"missing_values": 95.0, "schema": 100.0},
        issues=[],
        metadata={"seed": 42}
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        output_path = f"{tmpdir}/test_report.html"
        result_path = HTMLReportGenerator.generate(report, output_path)

        assert Path(result_path).exists()

        with open(result_path, 'r') as f:
            content = f.read()

        assert "<!DOCTYPE html>" in content
        assert "Overall Score" in content
        assert "92.3" in content


def test_end_to_end_report_export():
    """Test full end-to-end report export workflow."""
    from datasentinel.models import AuditReport, Dataset, QualityIssue

    report = AuditReport(
        dataset_summary=Dataset(
            path="samples.csv",
            format="csv",
            dataset_type="tabular",
            row_count=50,
            column_names=["feature", "label", "id"],
            schema={"feature": "float", "label": "int", "id": "int"}
        ),
        overall_score=71.8,
        dimension_scores={
            "missing_values": 88.0,
            "schema": 90.0,
            "duplicates": 95.0,
            "outliers": 65.0,
            "class_imbalance": 78.0
        },
        issues=[
            QualityIssue(
                issue_id="ISSUE-001",
                dimension="missing_values",
                severity="medium",
                target="feature",
                evidence={"missing_count": 8, "total_count": 250, "missing_percentage": 3.2},
                explanation="Column 'feature' has 8 missing values (3.2% of 250 rows).",
                remediation="Impute missing values using column median or mean."
            ),
            QualityIssue(
                issue_id="ISSUE-002",
                dimension="outliers",
                severity="high",
                target="feature",
                evidence={"outlier_count": 5, "total_values": 250, "outlier_percentage": 2.0, "method": "iqr"},
                explanation="Column 'feature' contains 5 outliers (2.0% of 250 values) detected via IQR method.",
                remediation="Review outliers for data errors; consider winsorization or robust scaling."
            )
        ],
        metadata={"seed": 42, "version": "0.1.0", "detectors_run": ["missing_values", "outliers"]}
    )

    with tempfile.TemporaryDirectory() as tmpdir:
        # Export all three formats
        json_path = JSONReportGenerator.generate(report, f"{tmpdir}/report.json")
        md_path = MarkdownReportGenerator.generate(report, f"{tmpdir}/report.md")
        html_path = HTMLReportGenerator.generate(report, f"{tmpdir}/report.html")

        # Verify all files exist
        assert Path(json_path).exists()
        assert Path(md_path).exists()
        assert Path(html_path).exists()

        # Verify JSON content
        with open(json_path, 'r') as f:
            json_data = json.load(f)
        assert json_data["overall_score"] == 71.8
        assert len(json_data["issues"]) == 2

        # Verify Markdown contains key sections
        with open(md_path, 'r') as f:
            md_content = f.read()
        assert "Dimension Scores" in md_content
        assert "Issue" in md_content

        # Verify HTML contains key elements
        with open(html_path, 'r') as f:
            html_content = f.read()
        assert "Overall Score" in html_content
        assert "71.8" in html_content


def test_report_no_raw_dataset_mutation():
    """Test that report generation does not mutate raw dataset (read-only)."""
    import tempfile
    import os

    # Create a sample CSV
    csv_content = "id,feature,target\n1,10.5,0\n2,20.3,1\n3,15.1,0\n"
    csv_path = tempfile.mktemp(suffix=".csv")
    with open(csv_path, 'w') as f:
        f.write(csv_content)

    try:
        from datasentinel.models import AuditReport, Dataset
        from datasentinel.auditors.tabular_engine import TabularAuditEngine
        from datasentinel.utils.config import AuditConfig

        # Read original content
        with open(csv_path, 'r') as f:
            original_content = f.read()

        # Run audit (reports written to temp dir, not mutating source)
        config = AuditConfig(seed=42)
        engine = TabularAuditEngine(config)
        report = engine.run_audit(csv_path)

        # Read file after audit
        with open(csv_path, 'r') as f:
            after_content = f.read()

        # Content should be identical (no in-place mutation)
        assert original_content == after_content, \
            "Raw input dataset was mutated during audit!"

    finally:
        # Clean up
        if os.path.exists(csv_path):
            os.unlink(csv_path)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])