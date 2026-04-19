import json

from rich import box
from rich.console import Console
from rich.table import Table

from models import Finding

console = Console()

_SEVERITY_COLORS = {
    "error": "bold red",
    "warning": "yellow",
    "info": "blue",
}

_SEVERITY_ORDER = {"error": 0, "warning": 1, "info": 2}


def _sort_key(finding: Finding) -> tuple:
    return (
        _SEVERITY_ORDER.get(finding.severity, 99),
        finding.source_file,
        finding.group_name,
        finding.rule_name,
    )


def report_terminal(findings: list[Finding], errors: list[str]) -> None:
    for err in errors:
        console.print(f"[bold red]PARSE ERROR:[/] {err}")

    if not findings:
        if not errors:
            console.print("[bold green]✓ No issues found.[/]")
        return

    sorted_findings = sorted(findings, key=_sort_key)

    table = Table(box=box.SIMPLE_HEAD, show_lines=True, expand=False)
    table.add_column("Severity", width=9, no_wrap=True)
    table.add_column("File", width=24, no_wrap=True)
    table.add_column("Rule", width=28)
    table.add_column("Check ID", width=24, no_wrap=True)
    table.add_column("Message & Suggestion")

    for f in sorted_findings:
        color = _SEVERITY_COLORS.get(f.severity, "white")
        table.add_row(
            f"[{color}]{f.severity.upper()}[/{color}]",
            f.source_file,
            f"{f.group_name}/{f.rule_name}",
            f.check_id,
            f"{f.message}\n[dim italic]{f.suggestion}[/dim italic]",
        )

    console.print(table)

    errors_count = sum(1 for f in findings if f.severity == "error")
    warnings_count = sum(1 for f in findings if f.severity == "warning")
    info_count = sum(1 for f in findings if f.severity == "info")
    console.print(
        f"\n[bold]Summary:[/] "
        f"[bold red]{errors_count} error(s)[/bold red]  "
        f"[yellow]{warnings_count} warning(s)[/yellow]  "
        f"[blue]{info_count} info[/blue]"
    )


def report_json(findings: list[Finding], errors: list[str]) -> None:
    output = {
        "parse_errors": errors,
        "findings": [
            {
                "severity": f.severity,
                "rule": f.rule_name,
                "group": f.group_name,
                "file": f.source_file,
                "check_id": f.check_id,
                "message": f.message,
                "suggestion": f.suggestion,
            }
            for f in sorted(findings, key=_sort_key)
        ],
        "summary": {
            "total": len(findings),
            "errors": sum(1 for f in findings if f.severity == "error"),
            "warnings": sum(1 for f in findings if f.severity == "warning"),
            "info": sum(1 for f in findings if f.severity == "info"),
        },
    }
    print(json.dumps(output, indent=2))
