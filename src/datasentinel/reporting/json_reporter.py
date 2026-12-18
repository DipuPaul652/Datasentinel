"""JSON report generator for DataSentinel audit results."""

import json
from pathlib import Path
from typing import Any
from datetime import datetime
from datasentinel.models import AuditReport


class JSONReportGenerator:
    """Generate JSON report from AuditReport object."""

    @staticmethod
    def generate(report: AuditReport, output_path: str) -> str:
        """
        Generate JSON report from an AuditReport.

        Args:
            report: AuditReport instance
            output_path: Path to write JSON report to

        Returns:
            Path to generated report
        """
        report_dict = report.model_dump(mode="json")

        # Add human-readable formatting improvements
        report_dict["generated_at"] = datetime.utcnow().isoformat() + "Z"
        report_dict["report_format"] = "json"
        report_dict["version"] = "0.1.0"

        # Ensure Path objects are serialized
        if "dataset_summary" in report_dict and "path" in report_dict["dataset_summary"]:
            report_dict["dataset_summary"]["path"] = str(
                report_dict["dataset_summary"]["path"]
            )

        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, 'w') as f:
            json.dump(report_dict, f, indent=2, default=str)

        logger = __import__("logging").getLogger("datasentinel.reporting")
        logger.info(f"JSON report generated: {output_file}")

        return str(output_file)

    @staticmethod
    def from_report_obj(report: AuditReport) -> dict:
        """Convert AuditReport to dict suitable for JSON serialization."""
        return report.model_dump(mode="json")


def export_audit_report_json(report: AuditReport, output_dir: str, prefix: str = "audit_report") -> str:
    """
    Convenience function to export audit report as JSON.

    Args:
        report: AuditReport instance
        output_dir: Output directory
        prefix: Filename prefix

    Returns:
        Path to generated JSON file
    """
    import os
    output_path = os.path.join(output_dir, f"{prefix}.json")
    return JSONReportGenerator.generate(report, output_path)