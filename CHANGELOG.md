# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-12-09

### Added

- `guardrail_lint.py`: single-file linter with no third-party dependencies (Python 3.9+).
- Checks `GR001`–`GR012`: missing guardrails, prose without rules, empty deny lists,
  allow/deny contradictions, wildcard-only patterns, backslash patterns, duplicates,
  unenforced prose rules, and shell wildcards that make deny rules unreachable.
- `--strict`, `--json` and `--version` flags; exit codes `0` / `1` / `2`.
- `examples/good` and `examples/bad` fixtures reproducing each finding.
- 17 tests covering every check plus the CLI contract.
