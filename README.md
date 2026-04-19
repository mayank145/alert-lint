# alert-lint

A CLI tool that reads Prometheus alerting rule YAML files and flags the issues that actually hurt you in production — noisy alerts that wake people up for nothing, missing context that leaves an on-call engineer staring at a rule name with no idea what to do, and structural problems that silently break routing.

## Usage

```bash
pip install -r requirements.txt

python alert_lint.py examples/sample_rules.yaml
python alert_lint.py rules/
python alert_lint.py rules/*.yaml --format json
python alert_lint.py rules/*.yaml --severity error
```

Exit code is `0` on a clean run, `1` if there are any `error`-severity findings or parse failures — so it drops straight into a CI gate without extra scripting.

## Checks

| ID | Severity | What it catches |
|----|----------|-----------------|
| `MISSING_FOR_CLAUSE` | warning | No `for:` duration — fires on any transient spike |
| `SHORT_FOR_DURATION` | info | `for:` ≤ 60s — usually too tight for infrastructure alerts |
| `MISSING_SEVERITY_LABEL` | error | No `severity` label — Alertmanager can't route it |
| `MISSING_SUMMARY` | warning | No `summary` annotation — zero context for on-call |
| `MISSING_DESCRIPTION` | warning | No `description` annotation — no instance, value, or next step |
| `MISSING_RUNBOOK` | warning | No runbook link — engineer improvises during the incident |
| `BROAD_SELECTOR` | warning | No label matchers in PromQL — matches every series for that metric |
| `DUPLICATE_ALERT_NAME` | error | Same alert name in multiple groups — breaks Alertmanager deduplication |
| `ABSENT_WITHOUT_FOR` | warning | `absent()` with no `for:` — fires on every normal service restart |

## Project structure

```
├── alert_lint.py       CLI entrypoint
├── models.py           AlertRule, RuleGroup, Finding dataclasses
├── parser.py           YAML reader
├── checkers.py         All 8 checker functions
├── engine.py           Runs checkers over every rule
├── reporter.py         Terminal table and JSON output
├── examples/
│   └── sample_rules.yaml
└── requirements.txt
```

## Decisions and tradeoffs

**Why Python.** It's my strongest language and the libraries I needed — PyYAML, Click, Rich — are exactly the right tools for this. Go was the other option; you get a compiled binary with no runtime dependency, which is genuinely useful for distribution. But for a linter running on local files, startup time isn't the bottleneck, and Python let me move faster and produce code that's easier to walk through.

**Checker design.** Every per-rule checker has the same signature: `check_*(rule: AlertRule) -> list[Finding]`. That uniformity means the engine is just a loop — it doesn't need to know anything about what each checker does. Adding a new check is writing one function and appending it to a list; nothing else changes. I looked at a class hierarchy with an abstract `Checker` base, but there's no shared state and no lifecycle here, so that would've been structure for its own sake.

**What I prioritised.** I worked roughly in order of how badly missing each thing hurts during an actual incident. `MISSING_FOR_CLAUSE` is the loudest problem in practice — it's the check I've seen cause the most unnecessary pages. `MISSING_SEVERITY_LABEL` breaks routing entirely so it gets `error` severity. `DUPLICATE_ALERT_NAME` is a correctness bug, not a style issue. Everything else — annotations, runbook, selectors — degrades the on-call experience in ways that compound under pressure.

**What I skipped.** PromQL syntax validation was the obvious next check. Catching `rate(http_requests_total[5m)` would be valuable. The problem is there's no production-quality PromQL parser in Python that doesn't either wrap a Go binary or require a running Prometheus instance. A linter that needs Prometheus running to work is much harder to use in CI, which is the main automated use case. I decided that tradeoff wasn't worth it for this scope.

I also skipped enforcing `severity` label *values* (e.g., requiring it to be `critical | warning | info`). That kind of rule belongs in a config file where teams can define their own taxonomy. Hardcoding it would make the tool opinionated in a way that doesn't generalise.

**Output formats.** Terminal output with Rich because that's what engineers actually look at interactively. JSON with `--format json` because that's what CI scripts parse. I didn't add Markdown or HTML — both audiences are already covered and more formats just means more serialisation code to maintain.

## What I'd add next

A `.alert-linter.yaml` config file is the most useful thing missing right now. Teams should be able to suppress specific check IDs or adjust thresholds — the 60-second `for:` cutoff is hardcoded, and a team running critical latency alerts might legitimately want `for: 30s`. Everything else (SARIF output for GitHub annotations, parallel parsing for large rule sets) is nice to have but this is the one that would change how people actually use the tool day to day.
