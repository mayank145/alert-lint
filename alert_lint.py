#!/usr/bin/env python3

import glob as glob_module
import sys
from pathlib import Path

import click

from engine import run_checks
from parser import parse_files
from reporter import report_json, report_terminal


def _expand_paths(raw_paths) -> list[str]:
    file_paths: list[str] = []
    for raw in raw_paths:
        expanded = glob_module.glob(raw, recursive=True)
        if expanded:
            for p in expanded:
                path = Path(p)
                if path.is_dir():
                    file_paths.extend(str(f) for f in path.rglob("*.yaml"))
                    file_paths.extend(str(f) for f in path.rglob("*.yml"))
                else:
                    file_paths.append(str(path))
        else:
            path = Path(raw)
            if path.is_dir():
                file_paths.extend(str(f) for f in path.rglob("*.yaml"))
                file_paths.extend(str(f) for f in path.rglob("*.yml"))
            else:
                file_paths.append(raw)
    return sorted(set(file_paths))


@click.command()
@click.argument("paths", nargs=-1, required=True)
@click.option(
    "--format", "output_format",
    default="terminal",
    type=click.Choice(["terminal", "json"]),
    show_default=True,
    help="Output format.",
)
@click.option(
    "--severity",
    default=None,
    type=click.Choice(["error", "warning", "info"]),
    help="Only show findings at or above this severity level.",
)
def main(paths, output_format: str, severity) -> None:
    """Analyze Prometheus alerting rule YAML files for quality issues."""
    file_paths = _expand_paths(paths)

    if not file_paths:
        click.echo("No YAML files found for the given paths.", err=True)
        sys.exit(1)

    groups, errors = parse_files(file_paths)
    findings = run_checks(groups)

    if severity:
        order = {"error": 0, "warning": 1, "info": 2}
        findings = [f for f in findings if order[f.severity] <= order[severity]]

    if output_format == "json":
        report_json(findings, errors)
    else:
        report_terminal(findings, errors)

    has_errors = any(f.severity == "error" for f in findings) or bool(errors)
    if has_errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
