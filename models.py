from dataclasses import dataclass, field
from typing import Optional


@dataclass
class AlertRule:
    name: str
    expr: str
    for_duration: Optional[str]
    labels: dict = field(default_factory=dict)
    annotations: dict = field(default_factory=dict)
    source_file: str = ""
    group_name: str = ""


@dataclass
class RuleGroup:
    name: str
    rules: list
    source_file: str = ""


@dataclass
class Finding:
    rule_name: str
    group_name: str
    source_file: str
    severity: str
    check_id: str
    message: str
    suggestion: str
