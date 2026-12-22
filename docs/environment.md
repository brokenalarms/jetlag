# Environments

Work happens in one of two places. Check which one you are in (`uname`) before running build or test commands; when a command behaves differently between them, record it here.

## macOS dev machine

The full toolchain: Xcode, Homebrew, `bd`.

- `make test` runs the script, web and design tests, then the Swift tests (`test-macos` is added only when `uname` is `Darwin`). The web tests need Node and npm. `make lint` runs ruff and pyrefly; `make check` runs lint and then test.
- `make test-macos`, `make build`, `make` and `make dmg` all run `xcodegen generate` first, so they need `brew install xcodegen`.
- `make test-scripts` bootstraps `scripts/.venv` on first run and re-installs whenever a requirements file changes.
- `tag` and `exiftool` are vendored in `scripts/tools/`; `SetFile` comes from the Xcode command-line tools (`xcode-select --install`).
- Tasks: `bd ready`, `bd prime`.

## Linux cloud container

Scripts and the web site only. Sessions usually run as root.

- **Script tests:** the suite puts the vendored `scripts/tools/exiftool` on `PATH` itself. Run:

  ```bash
  make test-scripts
  ```

  `make test-scripts` stops at the first failure (`-x`). To see every failure, run pytest directly after the venv exists:

  ```bash
  scripts/.venv/bin/pytest scripts/tests -q -n auto
  ```

- **Known failures as root:** root ignores `chmod`, so the tests that make a file unreadable or a folder read-only to force a failure see it succeed instead. These fail in a root container and pass on macOS and as an unprivileged user; anything else failing is a real regression:
  - `media_pipeline/test_pipeline_cli.py::TestSummaryOutput::test_summary_shows_failed_files`
  - `media_pipeline/test_pipeline_organize.py::TestPipelineOutcomeLines::test_apply_mentions_working_dir_only_when_preserved_for_inspection`
  - `media_pipeline/test_pipeline_archive.py::TestArchiveSourceIntegration::test_archive_skipped_when_a_file_failed`
  - `media_pipeline/test_pipeline_preflight.py::TestSourceReadOnly` (three tests) and `TestEveryCheckRunsTheSameWay::test_each_check_reports_refuses_and_takes_assent[source_read_only]`

  To run them for real, run them as an unprivileged user on a world-writable copy of `scripts/` and `pyproject.toml` (outside any root-only directory), with the venv's Python:

  ```bash
  R=$(mktemp -d /tmp/jetlag-unpriv.XXXX) && cp -r scripts pyproject.toml "$R" && chmod -R a+rwX "$R"
  cd "$R" && runuser -u nobody -- env HOME=/tmp PATH=$R/scripts/tools:$PATH \
    scripts/.venv/bin/python -m pytest -p no:cacheprovider scripts/tests/media_pipeline \
    -k "test_summary_shows_failed_files or test_apply_mentions_working_dir_only_when_preserved_for_inspection or test_archive_skipped_when_a_file_failed or SourceReadOnly or source_read_only"
  ```
- **ffmpeg:** the tests generate their media with `ffmpeg`. If a container lacks it, `apt-get install -y ffmpeg` (as CI does).
- **rsync:** the verify-card tests list a stand-in remote location with `rsync`; `apt-get install -y rsync` if it is missing.
- **macOS-only script tests** (Finder tags, birth time) carry `skipif` markers and are skipped on Linux.
- **No Swift or Xcode:** `macos/` cannot be built or tested here; CI does both on macOS. For any change under `macos/` (or a `scripts/` change the app depends on), put a reviewer test plan in the PR: a checklist of steps to run in the live app and what each should show.
- **Web:** Node and npm are available, so `web/` builds (`cd web && npm install && npm run build`). Chromium is preinstalled at `/opt/pw-browsers/chromium`, but not the build `web/`'s pinned Playwright expects, so point the screenshot script at it:

  ```bash
  CHROMIUM_PATH=/opt/pw-browsers/chromium npm run screenshot --prefix web
  ```
- **No `bd`:** work from `docs/specs/` and the user's instruction, and list newly found tasks in the PR description.

## CI

`.github/workflows/ci.yml` runs on pull requests on Ubuntu, not as root: the `test` job installs `ffmpeg` and `rsync` with apt, then runs `make test-scripts` (which uses the vendored `scripts/tools/exiftool`) and `make lint`; the `web-design` job runs `make test-web` and `make test-design`. It does not build or test the macOS app.

`.github/workflows/exiftool-bump.yml` runs weekly and on demand; it opens a PR bumping the vendored ExifTool to the latest production release in the same major version, after `make test-scripts` and `make lint` pass.

`.github/workflows/gyroflow-bump.yml` runs weekly and on demand, on macOS; it opens a PR raising `VERSION` in `scripts/tools/download-gyroflow.sh` to the latest stable release in the same major version, after installing the sha256-verified DMG and passing `test_generate_gyroflow.py`.

Neither workflow ever takes a new major version automatically.

`.github/workflows/macos.yml` runs on pull requests that touch `macos/`, `scripts/`, `design/`, the `Makefile` or the workflow, on macOS: it installs `xcodegen` and `ffmpeg`, then runs `make build` and `make test-macos` without `StreamingPerformanceTests`, which is for local runs only. It is not a required check.
