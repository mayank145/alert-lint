from pathlib import Path

import yaml

from models import AlertRule, RuleGroup


def parse_file(file_path: str) -> tuple[list[RuleGroup], list[str]]:
    try:
        content = Path(file_path).read_text(encoding="utf-8")
        data = yaml.safe_load(content)
    except FileNotFoundError:
        return [], [f"File not found: {file_path}"]
    except PermissionError:
        return [], [f"Permission denied: {file_path}"]
    except yaml.YAMLError as exc:
        return [], [f"Invalid YAML in {file_path}: {exc}"]

    if not data or "groups" not in data:
        return [], [f"No 'groups' key found in {file_path}"]

    groups: list[RuleGroup] = []
    for group_data in data.get("groups", []) or []:
        group_name = group_data.get("name", "unnamed") if group_data else "unnamed"
        rules: list[AlertRule] = []
        for rule_data in (group_data or {}).get("rules", []) or []:
            if not isinstance(rule_data, dict) or "alert" not in rule_data:
                continue
            rule = AlertRule(
                name=rule_data.get("alert", ""),
                expr=str(rule_data.get("expr", "")),
                for_duration=rule_data.get("for"),
                labels=rule_data.get("labels") or {},
                annotations=rule_data.get("annotations") or {},
                source_file=file_path,
                group_name=group_name,
            )
            rules.append(rule)
        groups.append(RuleGroup(name=group_name, rules=rules, source_file=file_path))

    return groups, []


def parse_files(file_paths: list[str]) -> tuple[list[RuleGroup], list[str]]:
    all_groups: list[RuleGroup] = []
    all_errors: list[str] = []
    for path in file_paths:
        groups, errors = parse_file(path)
        all_groups.extend(groups)
        all_errors.extend(errors)
    return all_groups, all_errors
