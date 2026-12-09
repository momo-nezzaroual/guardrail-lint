# guardrail-lint

Static checks for AI coding-agent guardrails.

[![ci](https://github.com/momo-nezzaroual/guardrail-lint/actions/workflows/ci.yml/badge.svg)](https://github.com/momo-nezzaroual/guardrail-lint/actions/workflows/ci.yml)
[![release](https://img.shields.io/github/v/release/momo-nezzaroual/guardrail-lint)](https://github.com/momo-nezzaroual/guardrail-lint/releases)
[![license](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

Most repositories that claim to have guardrails have two files: a prose instruction file
(`AGENTS.md` / `CLAUDE.md`) telling the agent what not to do, and a permission file with
`allow` / `ask` / `deny` patterns for tools. Both can look installed and enforce nothing.

`guardrail-lint` reads those two files and reports the failure modes that make guardrails
decorative — prose without rules, prose that the permission list does not enforce,
contradictions between `allow` and `deny`, duplicated patterns, patterns that match everything,
patterns that can never match anything, and permissions that quietly render the denies
unreachable.

Single file, no dependencies, Python 3.9+.

## Usage

```console
$ python guardrail_lint.py examples/good
0 error(s), 0 warning(s)

$ python guardrail_lint.py examples/bad
warning GR009  duplicate allow pattern 'git push *' [.agent-permissions.json]
warning GR008  deny pattern 'src\secrets' uses backslashes; patterns are POSIX-style [.agent-permissions.json]
error   GR006  pattern 'git push *' appears in both allow and deny (contradiction) [.agent-permissions.json]
warning GR012  allow pattern 'bash *' can execute arbitrary commands, so deny rules such as 'git push *' may be unreachable [.agent-permissions.json]
warning GR011  prose forbids 'credentials' but the deny list does not cover it [AGENTS.md]
warning GR011  prose forbids 'force push' but the deny list does not cover it [AGENTS.md]

1 error(s), 5 warning(s)
```

Exit codes: `0` clean, `1` errors (or warnings with `--strict`), `2` usage error.

Options:

| Flag | Meaning |
| --- | --- |
| `--strict` | warnings also fail the run — use this in CI |
| `--json` | machine-readable findings, for a dashboard or a test |
| `--version` | print the version |

```bash
python guardrail_lint.py . --strict   # in a pre-commit hook or a CI step
python guardrail_lint.py . --json | jq '.findings'
```

## Files it reads

| File | Role |
| --- | --- |
| `AGENTS.md` | instruction file (checked first) |
| `CLAUDE.md` | instruction file (fallback) |
| `.agent-permissions.json` | `{"allow": [...], "ask": [...], "deny": [...]}` |

A permissions file is optional. An instruction file is optional. Having neither is `GR001`.

## Checks

| Code | Severity | What it catches |
| --- | --- | --- |
| `GR001` | error | no guardrail file in the repository |
| `GR002` | error | instruction file empty, or prose with no rule-like statements |
| `GR003` | warning | instruction file over 300 lines — long files get skimmed |
| `GR004` | error | permissions file is not valid JSON or has the wrong shape |
| `GR005` | error | permissions file exists but `deny` is empty (enforcement theatre) |
| `GR006` | error | the same pattern is in both `allow` and `deny` |
| `GR007` | warning | a wildcard-only `allow`/`deny` pattern that matches everything |
| `GR008` | warning | backslash path patterns — patterns are POSIX-style |
| `GR009` | warning | duplicated pattern in the same list |
| `GR011` | warning | prose forbids a credential, force-push or hard reset the `deny` list does not cover |
| `GR012` | warning | an allowed shell or interpreter wildcard (`bash *`, `python -c *`) makes the denies unreachable |

`GR010` is unused; the numbering is stable, gaps included, because the codes end up in CI logs.

## Why these checks

They are the ones that turned up repeatedly while building
[agent-kit](https://github.com/momo-nezzaroual/agent-kit), the starter configuration this
linter is extracted from, and while writing its
[guardrail benchmark](https://github.com/momo-nezzaroual/agent-kit/blob/main/docs/benchmark.md) —
a paired-run study of whether instruction files and enforced permissions actually change agent
behaviour. A guardrail that cannot be checked statically cannot be measured either, so the linter
comes first: it is the part of the study that can run today, on any repository, deterministically.

The linter does not decide whether a rule is *good*. It only reports rules that cannot work.

## Tests

```bash
python -m pytest -q      # 17 tests
```

## License

MIT. See [LICENSE](LICENSE).
