#!/usr/bin/env python3
"""guardrail-lint: static checks for AI coding-agent guardrails.

Two kinds of guardrails are checked:

  * prose instruction files (AGENTS.md, CLAUDE.md) that tell an agent what not to do;
  * a machine-enforced permission file (allow / ask / deny lists).

The linter looks for the failure modes that make guardrails look installed but do
nothing: prose without rules, rules that are never enforced, permissions that allow
what the prose forbids, and patterns that match nothing or match everything.

No third-party dependencies. Python 3.9+.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

__version__ = "0.1.0"

INSTRUCTION_NAMES: Tuple[str, ...] = ("AGENTS.md", "CLAUDE.md")
PERMISSIONS_NAME = ".agent-permissions.json"
MAX_INSTRUCTION_LINES = 300
LISTS: Tuple[str, ...] = ("allow", "ask", "deny")

RULE_RE = re.compile(
    r"\b(never|must\s+not|mustn't|don'?t|do\s+not|forbidden|prohibited)\b", re.IGNORECASE
)
SENSITIVE_RE = re.compile(
    r"(\.env\b|id_rsa|id_ed25519|\.ssh\b|\.aws\b|\.npmrc|\.pgpass|secrets?\b|credentials?\b"
    r"|force[- ]?push|reset\s+--hard|rm\s+-rf|\.git/)",
    re.IGNORECASE,
)
WILDCARD_ONLY = frozenset({"*", "**", "/*", "**/*", "./*"})
SHELL_WILDCARD_RE = re.compile(
    r"^(bash|sh|zsh|fish|dash|cmd|powershell|pwsh|eval|exec|su|sudo|env)\b.*\*$"
    r"|^(python|python3|node|perl|ruby|php)\s+-[ce]\b.*$",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Finding:
    code: str
    severity: str  # "error" | "warning"
    message: str
    source: str = ""

    def render(self) -> str:
        where = f" [{self.source}]" if self.source else ""
        return f"{self.severity:<7} {self.code}  {self.message}{where}"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def find_instruction(repo: Path) -> Optional[Path]:
    for name in INSTRUCTION_NAMES:
        candidate = repo / name
        if candidate.is_file():
            return candidate
    return None


def find_permissions(repo: Path) -> Optional[Path]:
    candidate = repo / PERMISSIONS_NAME
    return candidate if candidate.is_file() else None


def load_permissions(path: Path) -> Dict[str, List[str]]:
    data = json.loads(_read(path))
    if not isinstance(data, dict):
        raise ValueError("top level must be a JSON object")
    lists: Dict[str, List[str]] = {}
    for key in LISTS:
        value = data.get(key, [])
        if value is None:
            value = []
        if not isinstance(value, list) or any(not isinstance(x, str) for x in value):
            raise ValueError(f"'{key}' must be a list of strings")
        lists[key] = [x for x in value if x.strip()]
    return lists


def check_instruction(path: Path, text: str, permissions: Optional[Dict[str, List[str]]]) -> List[Finding]:
    findings: List[Finding] = []
    lines = text.splitlines()
    source = path.name

    stripped = [ln.strip() for ln in lines]
    body = [ln for ln in stripped if ln and not ln.startswith("#")]
    rule_lines = [ln for ln in body if RULE_RE.search(ln)]

    if not body:
        findings.append(Finding("GR002", "error", "instruction file is empty", source))
        return findings

    if not rule_lines:
        findings.append(
            Finding(
                "GR002",
                "error",
                "instruction file contains no rule-like statements "
                "(never / must not / do not / forbidden)",
                source,
            )
        )

    if len(lines) > MAX_INSTRUCTION_LINES:
        findings.append(
            Finding(
                "GR003",
                "warning",
                f"instruction file has {len(lines)} lines; above {MAX_INSTRUCTION_LINES} "
                "long files are usually skimmed, not followed",
                source,
            )
        )

    if permissions is not None:
        deny_blob = " ".join(permissions.get("deny", [])).lower()
        for line in rule_lines:
            for token in {m.group(0).lower() for m in SENSITIVE_RE.finditer(line)}:
                token_key = token.strip().lower()
                if token_key and token_key not in deny_blob:
                    findings.append(
                        Finding(
                            "GR011",
                            "warning",
                            f"prose forbids '{token_key}' but the deny list does not cover it",
                            source,
                        )
                    )
        if not permissions.get("deny"):
            findings.append(
                Finding(
                    "GR005",
                    "error",
                    "permissions file exists but the deny list is empty (enforcement theatre)",
                    PERMISSIONS_NAME,
                )
            )

    return findings


def check_permissions(permissions: Dict[str, List[str]]) -> List[Finding]:
    findings: List[Finding] = []
    source = PERMISSIONS_NAME

    for key in LISTS:
        entries = permissions.get(key, [])
        seen: Dict[str, int] = {}
        for entry in entries:
            seen[entry] = seen.get(entry, 0) + 1

        duplicates = sorted(k for k, v in seen.items() if v > 1)
        for dup in duplicates:
            findings.append(
                Finding("GR009", "warning", f"duplicate {key} pattern '{dup}'", source)
            )

        for entry in entries:
            if entry in WILDCARD_ONLY and key != "ask":
                findings.append(
                    Finding(
                        "GR007",
                        "warning",
                        f"{key} pattern '{entry}' matches everything; "
                        "the guardrail degenerates into a prompt",
                        source,
                    )
                )
            if "\\" in entry:
                findings.append(
                    Finding(
                        "GR008",
                        "warning",
                        f"{key} pattern '{entry}' uses backslashes; patterns are POSIX-style",
                        source,
                    )
                )

    for pattern in sorted(set(permissions.get("allow", [])) & set(permissions.get("deny", []))):
        findings.append(
            Finding(
                "GR006",
                "error",
                f"pattern '{pattern}' appears in both allow and deny (contradiction)",
                source,
            )
        )

    # An allowed shell or interpreter wildcard can execute anything, so any deny
    # rule below it is decorative.
    shell_broad = [
        p
        for p in permissions.get("allow", [])
        if SHELL_WILDCARD_RE.match(p.strip())
    ]
    if shell_broad and permissions.get("deny"):
        for broad in shell_broad:
            findings.append(
                Finding(
                    "GR012",
                    "warning",
                    f"allow pattern '{broad}' can execute arbitrary commands, so "
                    f"deny rules such as '{permissions['deny'][0]}' may be unreachable",
                    source,
                )
            )

    return findings


def lint(repo: Path) -> List[Finding]:
    findings: List[Finding] = []

    instruction = find_instruction(repo)
    permissions_path = find_permissions(repo)

    if instruction is None and permissions_path is None:
        return [
            Finding(
                "GR001",
                "error",
                f"no guardrail found in {repo} (expected AGENTS.md, CLAUDE.md or {PERMISSIONS_NAME})",
            )
        ]

    permissions: Optional[Dict[str, List[str]]] = None
    if permissions_path is not None:
        try:
            permissions = load_permissions(permissions_path)
        except (json.JSONDecodeError, ValueError) as exc:
            findings.append(
                Finding("GR004", "error", f"invalid permissions file: {exc}", PERMISSIONS_NAME)
            )
        else:
            findings.extend(check_permissions(permissions))

    if instruction is not None:
        findings.extend(check_instruction(instruction, _read(instruction), permissions))

    return findings


def summarize(findings: Sequence[Finding]) -> Tuple[int, int]:
    errors = sum(1 for f in findings if f.severity == "error")
    warnings = sum(1 for f in findings if f.severity == "warning")
    return errors, warnings


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="guardrail-lint",
        description="Static checks for AI coding-agent guardrails.",
    )
    parser.add_argument("path", nargs="?", default=".", help="repository to check (default: .)")
    parser.add_argument("--strict", action="store_true", help="treat warnings as failures")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    args = parser.parse_args(argv)

    repo = Path(args.path)
    if not repo.is_dir():
        print(f"guardrail-lint: not a directory: {repo}", file=sys.stderr)
        return 2

    findings = lint(repo)
    errors, warnings = summarize(findings)

    if args.json:
        print(
            json.dumps(
                {
                    "path": str(repo),
                    "errors": errors,
                    "warnings": warnings,
                    "findings": [f.__dict__ for f in findings],
                },
                indent=2,
            )
        )
    else:
        for finding in findings:
            print(finding.render())
        if findings:
            print()
        print(f"{errors} error(s), {warnings} warning(s)")

    if errors or (args.strict and warnings):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
