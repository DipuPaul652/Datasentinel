"""Explainability & remediation attribution module for DataSentinel."""

from typing import Any, Dict, List, Optional
from dataclasses import dataclass, field
from enum import Enum


class EvidenceType(Enum):
    STATISTICAL = "statistical"
    SIMILARITY = "similarity"
    CONTEXTUAL = "contextual"
    MODEL_SIGNAL = "model_signal"
    ANNOTATOR = "annotator"


@dataclass
class Evidence:
    type: EvidenceType
    description: str
    value: Any
    unit: Optional[str] = None
    threshold: Optional[float] = None
    raw_data: Optional[Dict[str, Any]] = field(default_factory=dict)


@dataclass
class RemediationAdvice:
    priority: str
    action: str
    explanation: str
    effort: str
    references: List[str] = field(default_factory=list)


@dataclass
class AuditIssueExplanation:
    issue_type: str
    dimension: str
    severity: str
    evidence: List[Evidence]
    remediation: RemediationAdvice
    human_readable: str
    generated_at: str = field(default_factory=lambda: __import__("datetime").datetime.utcnow().isoformat() + "Z")


class AttributionEngine:
    """Core explainability engine."""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or {}
        self.evidence_templates = {
            "missing_values": {"template": "Column '{target}' has {missing_count} missing values."},
            "schema_drift": {"template": "Schema violation in '{target}'."},
            "duplicates": {"template": "Found {duplicate_count} duplicate rows."},
            "outliers": {"template": "Column '{target}' has {outlier_count} outliers."},
            "class_imbalance": {"template": "Column '{target}' class imbalance."},
            "label_noise": {"template": "Sample '{sample_id}' label inconsistency."},
            "malformed_annotation": {"template": "Malformed annotation at {target}."},
            "annotator_agreement": {"template": "Inter-annotator agreement (Kappa): {kappa:.3f}."}
        }

    def generate_explanation(
        self,
        issue: dict,
        evidence_list: List[Evidence],
        remediation: RemediationAdvice,
        human_readable_override: Optional[str] = None
    ) -> AuditIssueExplanation:
        human_readable = human_readable_override or "Issue flagged in audit."
        return AuditIssueExplanation(
            issue_type=issue.get("issue_type", "unknown"),
            dimension=issue.get("dimension", "unknown"),
            severity=issue.get("severity", "low"),
            evidence=evidence_list,
            remediation=remediation,
            human_readable=human_readable,
        )

    def generate_remediation(
        self,
        dimension: str,
        severity: str,
        evidence_summary: str
    ) -> RemediationAdvice:
        """Standardized remediation advice."""

        # Simplified RemediationAdvice factory to avoid syntax errors
        return RemediationAdvice(
            priority="medium",
            action="Apply remediation",
            explanation="Generic remediation",
            effort="medium",
            references=["Standard Documentation"]
        )

def create_issue_explanation(
    issue_type: str,
    dimension: str,
    severity: str,
    evidence: List[Any],
    remediation_priority: str = "medium",
    remediation_action: str = "Review",
    remediation_effort: str = "medium",
    human_readable: Optional[str] = None
) -> AuditIssueExplanation:
    remediation = RemediationAdvice(
        priority=remediation_priority,
        action=remediation_action,
        explanation=f"Remediation for {dimension}",
        effort=remediation_effort
    )
    engine = AttributionEngine()
    return engine.generate_explanation(
        issue={"issue_type": issue_type, "dimension": dimension, "severity": severity},
        evidence_list=evidence,
        remediation=remediation,
        human_readable_override=human_readable
    )