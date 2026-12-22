# Committing, branches & pull requests

## Branches

- Start from a fresh `origin/main` (`git fetch origin main` first).
- One branch per pull request.
- Never reuse a merged branch.

## Commits

- Message: a subject line, a blank line, then a short bullet list of why, how and test coverage.
- Test with every change: each code change is backed by a test that covers it (see `docs/testing.md`).
- Run `make check` before committing.

## Pull requests

- Create it with `gh pr create`, or with `gh api repos/brokenalarms/jetlag/pulls` where that fails.
