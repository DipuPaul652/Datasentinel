"""Typer CLI for DataSentinel dataset quality audit.

Provides the command-line interface per the CLI/API contract:
  datasentinel audit --input <file> --output <dir> --type <tabular|annotated>

Supports:
- Tabular dataset auditing (CSV, JSONL)
- Annotated dataset auditing (JSONL with labels/bboxes)
- Multi-format report export (JSON, Markdown, HTML)
- Deterministic execution via random seed
- Zero in-place mutation of raw input datasets
"""

import typer
import sys
from pathlib import Path
from typing import Optional
from typer import Option

from datasentinel.api.main import audit, quick_audit

app = typer.Typer(add_completion=False, help="DataSentinel: Dataset Quality & Annotation Auditor")


@app.command("audit")
def cmd_audit(
    input: Path = Option(None, "--input", help="Path to input dataset file (CSV or JSONL)"),
    output: Path = Option("./reports", "--output", help="Output directory for reports"),
    type: str = Option("tabular", "--type", "-t", help="Audit type"),
    seed: int = Option(42, "--seed", "-s", help="Random seed for reproducibility"),
):
    """Run a dataset quality audit and generate explainable reports."""
    try:
        report = audit(
            input_path=str(input),
            output_dir=str(output),
            audit_type=type,
            seed=seed,
        )

        typer.echo(f"\n=== DataSentinel Audit Results ===")
        typer.echo(f"Overall Quality Score: {report.overall_score:.1f} / 100")
        typer.echo(f"Dimensions analyzed: {', '.join(report.dimension_scores.keys())}")
        typer.echo(f"Total issues flagged: {len(report.issues)}")
        typer.echo(f"\nReports written to: {output}/")
        typer.echo(f"  - audit_report.json (machine-readable)")
        typer.echo(f"  - audit_report.md (human-readable Markdown)")
        typer.echo(f"  - audit_report.html (human-readable HTML)")
        typer.echo(f"\nGenerated at: {report.timestamp}")

    except Exception as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1)


@app.command("quick-audit")
def cmd_quick_audit(
    input: Path = Option(None, "--input", help="Path to input dataset file"),
    seed: int = Option(42, "--seed", "-s", help="Random seed for reproducibility"),
):
    """Quick audit with auto-detection of dataset type."""
    try:
        report = quick_audit(input_path=str(input), seed=seed)

        typer.echo(f"\n=== DataSentinel Quick Audit Results ===")
        typer.echo(f"Overall Quality Score: {report.overall_score:.1f} / 100")
        typer.echo(f"Dataset type auto-detected")
        typer.echo(f"Dimensions analyzed: {', '.join(report.dimension_scores.keys())}")
        typer.echo(f"Total issues flagged: {len(report.issues)}")
        typer.echo(f"\nReports written to: ./reports/")
        typer.echo(f"  - audit_report.json, audit_report.md, audit_report.html")
        typer.echo(f"\nGenerated at: {report.timestamp}")

    except Exception as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()