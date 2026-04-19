import re
from typing import Optional

from models import AlertRule, Finding

_SHORT_FOR_THRESHOLD_SECONDS = 60
_DURATION_RE = re.compile(r"^(\d+)(s|m|h|d)$")
_SECONDS_PER_UNIT = {"s": 1, "m": 60, "h": 3600, "d": 86400}
_RUNBOOK_KEYS = {"runbook", "runbook_url"}


def _finding(rule: AlertRule, severity: str, check_id: str, message: str, suggestion: str) -> Finding:
    return Finding(
        rule_name=rule.name,
        group_name=rule.group_name,
        source_file=rule.source_file,
        severity=severity,
        check_id=check_id,
        message=message,
        suggestion=suggestion,
    )


def check_missing_for_clause(rule: AlertRule) -> list[Finding]:
    if rule.for_duration is None:
        return [_finding(
            rule, "warning", "MISSING_FOR_CLAUSE",
            f"Alert '{rule.name}' has no 'for:' duration.",
            "Add 'for: 5m' so the condition must persist before the alert fires.",
        )]
    return []


def _parse_duration_seconds(duration: str) -> Optional[int]:
    m = _DURATION_RE.fullmatch(duration.strip())
    if not m:
        return None
    return int(m.group(1)) * _SECONDS_PER_UNIT[m.group(2)]


def check_short_for_duration(rule: AlertRule) -> list[Finding]:
    if rule.for_duration is None:
        return []
    seconds = _parse_duration_seconds(rule.for_duration)
    if seconds is not None and seconds <= _SHORT_FOR_THRESHOLD_SECONDS:
        return [_finding(
            rule, "info", "SHORT_FOR_DURATION",
            f"Alert '{rule.name}' has a very short 'for:' duration ({rule.for_duration}).",
            "Consider increasing to 5m unless an immediate response is required.",
        )]
    return []


def check_missing_severity_label(rule: AlertRule) -> list[Finding]:
    if "severity" not in rule.labels:
        return [_finding(
            rule, "error", "MISSING_SEVERITY_LABEL",
            f"Alert '{rule.name}' has no 'severity' label.",
            "Add 'severity: critical', 'severity: warning', or 'severity: info'.",
        )]
    return []


def check_missing_annotations(rule: AlertRule) -> list[Finding]:
    findings: list[Finding] = []
    if "summary" not in rule.annotations:
        findings.append(_finding(
            rule, "warning", "MISSING_SUMMARY",
            f"Alert '{rule.name}' has no 'summary' annotation.",
            "Add a one-line summary, e.g. 'High error rate on {{ $labels.job }}'.",
        ))
    if "description" not in rule.annotations:
        findings.append(_finding(
            rule, "warning", "MISSING_DESCRIPTION",
            f"Alert '{rule.name}' has no 'description' annotation.",
            "Add a description using $labels and $value for on-call context.",
        ))
    return findings


def check_missing_runbook(rule: AlertRule) -> list[Finding]:
    if not _RUNBOOK_KEYS & rule.annotations.keys():
        return [_finding(
            rule, "warning", "MISSING_RUNBOOK",
            f"Alert '{rule.name}' has no runbook annotation.",
            "Add 'runbook: https://wiki.example.com/runbooks/<alert-name>'.",
        )]
    return []


def check_broad_selector(rule: AlertRule) -> list[Finding]:
    if "{" not in rule.expr:
        return [_finding(
            rule, "warning", "BROAD_SELECTOR",
            f"Alert '{rule.name}' has no label selectors in its PromQL expression.",
            "Scope the alert with label matchers, e.g. {env='prod', service='api'}.",
        )]
    return []


def check_duplicate_alert_names(rules_by_name: dict) -> list[Finding]:
    findings: list[Finding] = []
    for name, rules in rules_by_name.items():
        if len(rules) > 1:
            group_names = ", ".join(r.group_name for r in rules)
            for rule in rules:
                findings.append(_finding(
                    rule, "error", "DUPLICATE_ALERT_NAME",
                    f"Alert name '{name}' appears in {len(rules)} groups ({group_names}).",
                    "Alert names must be unique across all groups for correct routing.",
                ))
    return findings


def check_absent_without_for(rule: AlertRule) -> list[Finding]:
    if "absent(" in rule.expr and rule.for_duration is None:
        return [_finding(
            rule, "warning", "ABSENT_WITHOUT_FOR",
            f"Alert '{rule.name}' uses absent() but has no 'for:' clause.",
            "Add 'for: 5m' to give services time to restart before alerting.",
        )]
    return []


PER_RULE_CHECKERS = [
    check_missing_for_clause,
    check_short_for_duration,
    check_missing_severity_label,
    check_missing_annotations,
    check_missing_runbook,
    check_broad_selector,
    check_absent_without_for,
]
