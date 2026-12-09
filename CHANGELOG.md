# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.1] - 2026-12-10

### Added

- `CITATION.cff`, so the linter can be cited.
- `CONTRIBUTING.md`, `SECURITY.md`, `CODE_OF_CONDUCT.md` and an issue form for false positives
  and missed patterns.
- CI runs the tests on Python 3.9 to 3.13 and gates the two fixtures: `examples/good` must pass
  under `--strict`, and `examples/bad` must report exactly one error through `--json`.

### Changed

- Version is bumped to `0.1.1`; no check was added, changed or removed.

## [0.1.0] - 2026-12-09

### Added

- `guardrail_lint.py`: single-file linter with no third-party dependencies (Python 3.9+).
- Checks `GR001`–`GR012`: missing guardrails, prose without rules, empty deny lists,
  allow/deny contradictions, wildcard-only patterns, backslash patterns, duplicates,
  unenforced prose rules, and shell wildcards that make deny rules unreachable.
- `--strict`, `--json` and `--version` flags; exit codes `0` / `1` / `2`.
- `examples/good` and `examples/bad` fixtures reproducing each finding.
- 17 tests covering every check plus the CLI contract.
