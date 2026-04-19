from collections import defaultdict

from checkers import PER_RULE_CHECKERS, check_duplicate_alert_names
from models import Finding, RuleGroup


def run_checks(groups: list[RuleGroup]) -> list[Finding]:
    findings: list[Finding] = []
    rules_by_name = defaultdict(list)

    for group in groups:
        for rule in group.rules:
            rules_by_name[rule.name].append(rule)
            for checker in PER_RULE_CHECKERS:
                findings.extend(checker(rule))

    findings.extend(check_duplicate_alert_names(rules_by_name))
    return findings
