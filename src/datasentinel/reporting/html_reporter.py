"""HTML report generator for DataSentinel audit results."""

import jinja2
from pathlib import Path
from typing import Any
from datetime import datetime
from datasentinel.models import AuditReport


# Jinja2 environment for template rendering
env = jinja2.Environment(
    loader=jinja2.BaseLoader(),
    autoescape=True,
    trim_blocks=True,
    lstrip_blocks=True,
)


class HTMLReportGenerator:
    """Generate HTML report from AuditReport object."""

    _template_str = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>DataSentinel Audit Report - {{ report.report_id }}</title>
    <style>
        body { font-family: Arial, sans-serif; line-height: 1.6; margin: 40px; color: #333; }
        h1, h2, h3 { color: #2c3e50; }
        .report-header { padding-bottom: 20px; border-bottom: 2px solid #e0e0e0; margin-bottom: 30px; }
        .score-badge { display: inline-block; padding: 5px 10px; background: #3498db; color: white; border-radius: 4px; font-size: 1.2em; }
        .issue-card { border: 1px solid #ddd; margin: 20px 0; padding: 20px; border-radius: 8px; background: #fafafa; }
        .issue-card.critical { border-left: 4px solid #e74c3c; }
        .issue-card.high { border-left: 4px solid #e67e22; }
        .issue-card.medium { border-left: 4px solid #f1c40f; }
        .issue-card.low { border-left: 4px solid #2ecc71; }
        .dimension-row { display: flex; justify-content: space-between; margin: 10px 0; }
        .status-good { color: #27ae60; }
        .status-fair { color: #f1c40f; }
        .status-poor { color: #e74c3c; }
        table { width: 100%; border-collapse: collapse; margin: 20px 0; }
        th, td { padding: 10px; text-align: left; border-bottom: 1px solid #ddd; }
        th { background: #f5f5f5; }
    </style>
</head>
<body>
    <div class="report-header">
        <h1>DataSentinel Audit Report</h1>
        <div>
            <span class="score-badge">Overall Score: {{ "%.1f" | format(report.overall_score) }} / 100</span>
            <report-id>Report ID: {{ report.report_id }}</report-id>
            <generated-at>Generated: {{ report.generated_at }}</generated-at>
            <dataset-path>Dataset: {{ report.dataset_summary.path }}</dataset-path>
            <row-count>Records: {{ report.dataset_summary.row_count }}</row-count>
        </div>
    </div>

    <h2>Dimension Scores</h2>
    <table>
        <thead>
            <tr>
                <th>Dimension</th>
                <th>Score</th>
                <th>Status</th>
            </tr>
        </thead>
        <tbody>
        {% for dim, score in report.dimension_scores.items() %}
            <tr class="{% if score >= 80 %}status-good{% elif score >= 50 %}status-fair{% else %}status-poor{% endif %}">
                <td>{{ dim }}</td>
                <td><strong>{{ "%.1f" | format(score) }}</strong></td>
                <td>{% if score >= 80 %}Good{% elif score >= 50 %}Fair{% else %}Poor{% endif %}</td>
            </tr>
        {% endfor %}
        </tbody>
    </table>

    <h2>Total Issues: {{ report.issues | length }}</h2>

    {% for issue in report.issues %}
    <div class="issue-card {% if issue.severity == 'critical' %}critical{% elif issue.severity == 'high' %}high{% elif issue.severity == 'medium' %}medium{% else %}low{% endif %}">
        <h3>Issue {{ issue.issue_id }} - {{ issue.dimension | capitalize }} ({{ issue.severity }})</h3>
        <p><strong>Target:</strong> {{ issue.target }}</p>
        <p><strong>Evidence:</strong></p>
        <ul>
        {% for key, value in issue.evidence.items() %}
            <li><strong>{{ key }}:</strong> {{ value }}</li>
        {% endfor %}
        </ul>
        <p><strong>Explanation:</strong> {{ issue.explanation | default("No explanation available") }}</p>
        <p><strong>Remediation:</strong> {{ issue.remediation | default("No remediation advice available") }}</p>
    </div>
    {% endfor %}

    <h2>Metadata</h2>
    <ul>
        <li>Version: {{ report.metadata.get("version", "unknown") }}</li>
        <li>Config Seed: {{ report.metadata.get("config", {}).get("seed", "unknown") }}</li>
        <li>Detectors Run: {{ report.metadata.get("detectors_run", []) | join(", ") }}</li>
    </ul>
</body>
</html>"""

    @staticmethod
    def generate(report: AuditReport, output_path: str) -> str:
        """
        Generate HTML report from an AuditReport.

        Args:
            report: AuditReport instance
            output_path: Path to write HTML report to

        Returns:
            Path to generated report
        """
        template = env.from_string(HTMLReportGenerator._template_str)
        html_content = template.render(report=report)

        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, 'w') as f:
            f.write(html_content)

        logger = __import__("logging").getLogger("datasentinel.reporting")
        logger.info(f"HTML report generated: {output_file}")

        return str(output_file)


def export_audit_report_html(report: AuditReport, output_dir: str, prefix: str = "audit_report") -> str:
    """
    Convenience function to export audit report as HTML.

    Args:
        report: AuditReport instance
        output_dir: Output directory
        prefix: Filename prefix

    Returns:
        Path to generated HTML file
    """
    output_path = f"{prefix}.html"
    return HTMLReportGenerator.generate(report, output_path)