"""DataSentinel: Explainable AI-Based Dataset Quality & Annotation Auditor."""

__version__ = "0.1.0"

# Export core components for convenience
from datasentinel.models import (
    Dataset,
    QualityIssue,
    AuditReport,
    AuditConfig,
    DatasetType,
    DatasetFormat,
    Severity,
)

from datasentinel.auditors.tabular_engine import TabularAuditEngine
from datasentinel.auditors.annotation_engine import AnnotationAuditEngine
from datasentinel.api.main import audit, quick_audit
from datasentinel.explainability.attribution import (
    AttributionEngine,
    Evidence,
    RemediationAdvice,
    AuditIssueExplanation,
    create_issue_explanation,
)

from datasentinel.reporting.json_reporter import JSONReportGenerator, export_audit_report_json
from datasentinel.reporting.markdown_reporter import MarkdownReportGenerator, export_audit_report_md
from datasentinel.reporting.html_reporter import HTMLReportGenerator, export_audit_report_html

from datasentinel.utils.config import set_global_seed, get_default_config, merge_config
from datasentinel.utils.logging import setup_logging, logger
