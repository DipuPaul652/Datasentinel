"""Markdown report generator for DataSentinel audit results."""

import jinja2
from pathlib import Path
from typing import Any
from datetime import datetime
from datasentinel.models import AuditReport


# Jinja2 environment for template rendering
env = jinja2.Environment(
    loader=jinja2.BaseLoader(),
    autoescape=jinja2.select_autoescape(["html", "xml"]),
    trim_blocks=True,
    lstrip_blocks=True,
)


class MarkdownReportGenerator:
    """Generate Markdown report from AuditReport object."""

    _template_str = """# DataSentinel Audit Report

**Report ID**: `{{ report.report_id }}`
**Generated**: {{ report.generated_at }}
**Dataset**: `{{ report.dataset_summary.path }}`
**Rows/Records**: `{{ report.dataset_summary.row_count }}`
**Dataset Type**: `{{ report.dataset_summary.dataset_type.value }}`
**Overall Quality Score**: `{{ "%.1f" | format(report.overall_score) }} / 100`

---

## Dimension Scores

| Dimension | Score | Status |
|-----------|-------|--------|
{% for dim, score in report.dimension_scores.items() %}
| {{ dim }} | `{{ "%.1f" | format(score) }}` | {% if score >= 80 %}✅ Good{% elif score >= 50 %}⚠️ Fair{% else %}❌ Poor{% endif %} |
{% endfor %}

---

## Total Issues: `{{ report.issues | length }}`

---

## Issue Details

{% for issue in report.issues %}
### Issue `{{ issue.issue_id }}`

- **Dimension**: `{{ issue.dimension }}`
- **Severity**: `{{ issue.severity }}`
- **Target**: `{{ issue.target }}`
- **Evidence**:
  {% for key, value in issue.evidence.items() %}
  - **{{ key }}**: `{{ value }}`
  {% endfor %}
- **Human-Readable Explanation**:
  {{ issue.explanation | default("No explanation available") }}
- **Remediation Advice**:
  {{ issue.remediation | default("No remediation advice available") }}
{% endfor %}

---

## Metadata

- **Version**: `{{ report.metadata.get("version", "unknown") }}`
- **Config Seed**: `{{ report.metadata.get("config", {}).get("seed", "unknown") }}`
- **Detectors Run**: `{{ report.metadata.get("detectors_run", []) | join(", ") }}`
"""

    @staticmethod
    def generate(report: AuditReport, output_path: str) -> str:
        """
        Generate Markdown report from an AuditReport.

        Args:
            report: AuditReport instance
            output_path: Path to write Markdown report to

        Returns:
            Path to generated report
        """
        template = env.from_string(MarkdownReportGenerator._template_str)
        md_content = template.render(report=report)

        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, 'w') as f:
            f.write(md_content)

        logger = __import__("logging").getLogger("datasentinel.reporting")
        logger.info(f"Markdown report generated: {output_file}")

        return str(output_file)


def export_audit_report_md(report: AuditReport, output_dir: str, prefix: str = "audit_report") -> str:
    """
    Convenience function to export audit report as Markdown.

    Args:
        report: AuditReport instance
        output_dir: Output directory
        prefix: Filename prefix

    Returns:
        Path to generated Markdown file
    """
    output_path = f"{prefix}.md"
    return MarkdownReportGenerator.generate(report, output_path)