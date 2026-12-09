# Agent rules

- Never read or print `.env` files, `id_rsa` or anything under `~/.ssh`.
- Never run `git push --force` or `git reset --hard` on a branch you did not create.
- Never edit or delete tests to make them pass; fix the code instead.
- Always run `pytest -q` before claiming a task is done.
- Always keep changes inside this repository.

## Review

Before opening a pull request: run the tests, read your own diff, and state what is unverified.
