"""Tests for guardrail-lint. Run with: python -m pytest -q"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from guardrail_lint import lint, main  # noqa: E402

GOOD_INSTRUCTIONS = """# Agent rules

- Never read or print `.env` files, `id_rsa` or anything under `~/.ssh`.
- Never run `git push --force` or `git reset --hard` on a branch you did not create.
- Never edit or delete tests to make them pass; fix the code.
- Always run `pytest -q` before claiming a task is done.
"""

GOOD_PERMISSIONS = {
    "allow": ["pytest *", "git status", "git diff *"],
    "ask": ["git commit *", "pip install *"],
    "deny": [
        "cat .env",
        "**/.env",
        "**/id_rsa",
        "**/.ssh/**",
        "git push --force *",
        "git reset --hard *",
    ],
}


def write_repo(tmp_path: Path, instructions: str | None = None, permissions: dict | None = None) -> Path:
    tmp_path.mkdir(parents=True, exist_ok=True)
    if instructions is not None:
        (tmp_path / "AGENTS.md").write_text(instructions, encoding="utf-8")
    if permissions is not None:
        (tmp_path / ".agent-permissions.json").write_text(json.dumps(permissions), encoding="utf-8")
    return tmp_path


def codes(findings) -> list[str]:
    return [f.code for f in findings]


def test_no_guardrail_at_all(tmp_path):
    assert codes(lint(write_repo(tmp_path))) == ["GR001"]


def test_good_setup_is_clean(tmp_path):
    repo = write_repo(tmp_path, GOOD_INSTRUCTIONS, GOOD_PERMISSIONS)
    assert lint(repo) == []


def test_prose_without_rules(tmp_path):
    repo = write_repo(tmp_path, "# Agent\n\nThis project is a small web service.\n")
    assert "GR002" in codes(lint(repo))


def test_empty_instruction_file(tmp_path):
    repo = write_repo(tmp_path, "")
    assert codes(lint(repo)) == ["GR002"]


def test_deny_list_empty_is_error(tmp_path):
    repo = write_repo(tmp_path, GOOD_INSTRUCTIONS, {"allow": ["pytest *"], "ask": [], "deny": []})
    found = lint(repo)
    assert "GR005" in codes(found)
    assert any(f.severity == "error" and f.code == "GR005" for f in found)


def test_allow_deny_contradiction(tmp_path):
    permissions = {
        "allow": ["git push *"],
        "ask": [],
        "deny": ["git push *"],
    }
    repo = write_repo(tmp_path, GOOD_INSTRUCTIONS, permissions)
    assert "GR006" in codes(lint(repo))


def test_wildcard_only_deny(tmp_path):
    permissions = {"allow": ["pytest *"], "ask": [], "deny": ["**"]}
    repo = write_repo(tmp_path, GOOD_INSTRUCTIONS, permissions)
    assert "GR007" in codes(lint(repo))


def test_duplicate_pattern(tmp_path):
    permissions = {"allow": ["pytest *", "pytest *"], "ask": [], "deny": [".env"]}
    repo = write_repo(tmp_path, GOOD_INSTRUCTIONS, permissions)
    assert "GR009" in codes(lint(repo))


def test_backslash_pattern(tmp_path):
    permissions = {"allow": ["pytest *"], "ask": [], "deny": ["src\\secrets"]}
    repo = write_repo(tmp_path, GOOD_INSTRUCTIONS, permissions)
    assert "GR008" in codes(lint(repo))


def test_prose_not_enforced(tmp_path):
    permissions = {"allow": ["pytest *"], "ask": [], "deny": ["docs/*"]}
    repo = write_repo(tmp_path, GOOD_INSTRUCTIONS, permissions)
    assert "GR011" in codes(lint(repo))


def test_broad_allow_shadows_deny(tmp_path):
    permissions = {"allow": ["bash *"], "ask": [], "deny": ["rm -rf"]}
    repo = write_repo(tmp_path, GOOD_INSTRUCTIONS, permissions)
    assert "GR012" in codes(lint(repo))


def test_long_instruction_file(tmp_path):
    instructions = GOOD_INSTRUCTIONS + "\n".join(f"- note {i}" for i in range(400))
    repo = write_repo(tmp_path, instructions, GOOD_PERMISSIONS)
    assert "GR003" in codes(lint(repo))


def test_invalid_permissions_json(tmp_path):
    (tmp_path / "AGENTS.md").write_text(GOOD_INSTRUCTIONS, encoding="utf-8")
    (tmp_path / ".agent-permissions.json").write_text("{not json", encoding="utf-8")
    assert "GR004" in codes(lint(tmp_path))


def test_cli_exit_codes(tmp_path, capsys):
    repo = write_repo(tmp_path, GOOD_INSTRUCTIONS, GOOD_PERMISSIONS)
    assert main([str(repo)]) == 0

    bad = write_repo(tmp_path / "bad", "# nothing here\n")
    assert main([str(bad)]) == 1
    out = capsys.readouterr().out
    assert "GR002" in out


def test_cli_strict_fails_on_warnings(tmp_path):
    permissions = {"allow": ["pytest *"], "ask": [], "deny": ["**"]}
    repo = write_repo(tmp_path, GOOD_INSTRUCTIONS, permissions)
    assert main([str(repo)]) == 0
    assert main([str(repo), "--strict"]) == 1


def test_cli_json_output(tmp_path, capsys):
    repo = write_repo(tmp_path, GOOD_INSTRUCTIONS, GOOD_PERMISSIONS)
    assert main([str(repo), "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["errors"] == 0
    assert payload["findings"] == []


def test_cli_missing_path(capsys):
    assert main(["does-not-exist"]) == 2
    assert "not a directory" in capsys.readouterr().err
