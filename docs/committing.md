# Committing, branches and pull requests

- Start each change from a fresh `origin/main` (`git fetch origin main`).
- One branch per pull request. Never reuse a merged branch.
- Commit message and pull request title: `area: what changes`, lowercase, no full stop, plus the bead id for a tracked task.
- Body, after a blank line: short bullets for why, how and test coverage. Don't narrate the diff.
- Every change comes with a test that covers it.
- Run `make check` before pushing; `docs/testing.md` has the testing rules.
- Create the pull request with `gh pr create`. Where that fails, use `gh api repos/brokenalarms/jetlag/pulls`.
