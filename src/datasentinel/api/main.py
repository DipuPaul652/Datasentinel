"""Programmatic Python API for DataSentinel.

Exposes the `datasentinel.audit()` function per the CLI/API contract.
Provides a clean, type-safe interface for running dataset audits
without mutating raw input datasets.
"""

from pathlib import Path
from typing import Any, Dict, Optional
from datasentinel.models import AuditConfig, AuditReport, Dataset
from datasentinel.auditors.tabular_engine import TabularAuditEngine
from datasentinel.auditors.annotation_engine import AnnotationAuditEngine


def audit(
    input_path: str,
    output_dir: str,
    audit_type: str = "tabular",
    seed: int = 42,
) -> AuditReport:
    """
    Run a dataset quality audit and generate explainable reports.

    This is the core programmatic API function. It reads the input dataset,
    runs the appropriate audit engine (tabular or annotated), and writes
    comprehensive reports to the specified output directory without
    mutating the raw input file.

    Args:
        input_path: Path to the input dataset (CSV, JSONL for tabular;
                   JSONL for annotated datasets)
        output_dir: Directory where reports (JSON, Markdown, HTML) will be written
        audit_type: Type of audit to run ("tabular" or "annotated")
        seed: Random seed for reproducible results (default: 42)

    Returns:
        AuditReport containing overall scores, dimension breakdowns,
        flagged issues with evidence, and remediation advice

    Raises:
        ValueError: If audit_type is not "tabular" or "annotated"
        FileNotFoundError: If input_path does not exist
    """
    from datasentinel.utils.config import set_global_seed
    set_global_seed(seed)

    input_file = Path(input_path)
    if not input_file.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    # Create output directory
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    # Run appropriate audit engine
    config = AuditConfig(seed=seed)

    if audit_type == "tabular":
        engine = TabularAuditEngine(config)
        report = engine.run_audit(str(input_file))
    elif audit_type == "annotated":
        engine = AnnotationAuditEngine(config)
        report = engine.run_audit(str(input_file))
    else:
        raise ValueError(f"Invalid audit_type: {audit_type}. Must be 'tabular' or 'annotated'.")

    # Export reports in all three formats (constitution requirement:
    # human-readable explanations + machine-readable JSON/Markdown/HTML)
    from datasentinel.reporting.json_reporter import JSONReportGenerator
    from datasentinel.reporting.markdown_reporter import MarkdownReportGenerator
    from datasentinel.reporting.html_reporter import HTMLReportGenerator

    json_path = JSONReportGenerator.generate(report, str(output_path / "audit_report.json"))
    md_path = MarkdownReportGenerator.generate(report, str(output_path / "audit_report.md"))
    html_path = HTMLReportGenerator.generate(report, str(output_path / "audit_report.html"))

    report.metadata["report_files"] = {
        "json": json_path,
        "markdown": md_path,
        "html": html_path,
    }

    logger = __import__("logging").getLogger("datasentinel.api")
    logger.info(
        f"Audit complete: overall_score={report.overall_score:.1f}, "
        f"issues={len(report.issues)}, reports written to {output_path}"
    )

    return report


def quick_audit(
    input_path: str,
    output_dir: str = "./reports",
    seed: int = 42,
) -> AuditReport:
    """
    Quick audit with default settings.

    Convenience wrapper for `audit()` with type auto-detection based on
    file extension and default output directory.

    Args:
        input_path: Path to input dataset
        output_dir: Output directory (default: ./reports)
        seed: Random seed (default: 42)

    Returns:
        AuditReport with all findings
    """
    from pathlib import Path
    input_file = Path(input_path)
    suffix = input_file.suffix.lower()

    if suffix == ".csv":
        audit_type = "tabular"
    elif suffix == ".jsonl":
        # Auto-detect: try tabular first, fall back to annotated
        # Heuristic: if first record has "label" or "bbox" -> annotated
        try:
            import json
            with open(input_file, 'r') as f:
                first_line = f.readline().strip()
                if first_line:
                    record = json.loads(first_line)
                    if "label" in record or "bbox" in record:
                        audit_type = "annotated"
                    else:
                        audit_type = "tabular"
                else:
                    audit_type = "tabular"
        except (json.JSONDecodeError, Exception):
            audit_type = "tabular"
    else:
        audit_type = "tabular"

    return audit(input_path, output_dir, audit_type=audit_type, seed=seed)


# For direct CLI invocation: `python -m datasentinel.api --input <file> --output <dir>`
if __name__ == "__main__":
    import sys
    import argparse

    parser = argparse.ArgumentParser(description="DataSentinel: Dataset Quality Audit")
    parser.add_argument("--input", required=True, help="Path to input dataset file")
    parser.add_argument("--output", default="./reports", help="Output directory for reports")
    parser.add_argument("--type", choices=["tabular", "annotated"], default="tabular",
                        help="Audit type (default: tabular)")
    parser.add_argument("--seed", type=int, default=42, help="Random seed (default: 42)")

    args = parser.parse_args()

    report = audit(
        input_path=args.input,
        output_dir=args.output,
        audit_type=args.type,
        seed=args.seed,
    )

    print(f"\n=== DataSentinel Audit Results ===")
    print(f"Overall Quality Score: {report.overall_score:.1f} / 100")
    print(f"Dimensions analyzed: {', '.join(report.dimension_scores.keys())}")
    print(f"Total issues flagged: {len(report.issues)}")
    print(f"\nReports written to: {args.output}/")
    print(f"  - audit_report.json (machine-readable)")
    print(f"  - audit_report.md (human-readable Markdown)")
    print(f"  - audit_report.html (human-readable HTML)")
    print(f"\nGenerated at: {report.generated_at}")