# Security policy

## Scope

`guardrail-lint` reads two files from a repository and reports problems. In scope:

- path traversal through a crafted `path` argument or a symlink in the target tree;
- arbitrary file access outside the repository being linted;
- a denial of service via a pathological instruction file (e.g. pathological regular-expression
  behaviour in `RULE_RE`/`SECRET_SHELL_RE`-style patterns — see `guardrail_lint.py`).

## Reporting

Email **momo1252lh@gmail.com** with `guardrail-lint security` in the subject, or use private
vulnerability reporting on this repository. Do not open a public issue for an exploit.

## What is not a vulnerability

- A guardrail that passes the linter but fails at runtime. The linter reports rules that cannot
  work; it does not promise that rules which can work, will.
- A false positive or a missed pattern. Report those as ordinary issues with the two files attached.
