<!-- Fill in what applies and delete what does not. -->

## What this changes

<!-- One or two sentences: the behaviour before, and the behaviour after. -->

## Why

<!-- The issue or the reasoning behind the change. Write "Fixes #12" when the pull request closes an issue. -->

## How it was checked

<!-- The commands you ran and what they printed, for example: -->

```
python -m pytest
python guardrail_lint.py examples/good --strict
python guardrail_lint.py examples/bad --json
```

- [ ] All tests pass locally
- [ ] `examples/good` still passes under `--strict`
- [ ] `examples/bad` still reports exactly one error
- [ ] `CHANGELOG.md` has an entry under `Unreleased`

<!-- For a new check: include the pattern and a before/after example, and name the valid configurations
     it was run against. A check that fires on valid configuration is a regression. -->
