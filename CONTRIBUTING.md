# Contributing

## Rules

- The check list is the vocabulary: a new rule needs a code, a severity and a fixture in
  `examples/` that triggers it. No code without a fixture, no fixture without a test.
- Codes are stable once published. A retired code stays retired with its number skipped —
  CI logs outlive releases (`GR010` is already a gap on purpose).
- Keep the tool dependency-free and single-file. If a check needs a new dependency, it goes in
  a different tool.

## Run the tests

```bash
python -m pytest -q      # 17 tests
python guardrail_lint.py examples/good --strict     # must pass
python guardrail_lint.py examples/bad --strict      # must fail with GR006
```

## Pull requests

Small and focused, with a fixture. If a PR changes what a code means, it updates the README table
in the same commit.

## Issues

False positives are the most valuable bug reports here: paste the two guardrail files that tripped
the linter. Security reports go through [SECURITY.md](SECURITY.md), never a public issue.
