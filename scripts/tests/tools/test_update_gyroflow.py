"""Tests for scripts/tools/update-gyroflow.sh, which the weekly gyroflow-bump
workflow runs to pick the Gyroflow release to pin and to raise VERSION in
download-gyroflow.sh to it.

GitHub is never contacted: the releases list is served from a fixture file in
the shape `gh api --paginate repos/gyroflow/gyroflow/releases` prints (one JSON
array per page, concatenated), and the download-gyroflow.sh it reads and
rewrites is a temp copy of the real one."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from helpers import SCRIPT_DIR

UPDATE_GYROFLOW = SCRIPT_DIR / "tools" / "update-gyroflow.sh"
DOWNLOAD_GYROFLOW = SCRIPT_DIR / "tools" / "download-gyroflow.sh"
DMG_NAME = "Gyroflow-mac-universal.dmg"


def _parse(stdout: str) -> dict[str, str]:
    return dict(
        line[2:].split("=", 1)
        for line in stdout.splitlines()
        if line.startswith("@@") and "=" in line
    )


def _digest(version: str) -> str:
    return hashlib.sha256(version.encode()).hexdigest()


def _dmg_url(version: str) -> str:
    return f"https://github.com/gyroflow/gyroflow/releases/download/v{version}/{DMG_NAME}"


def release(version: str, *, draft: bool = False, prerelease: bool = False) -> dict:
    return {
        "tag_name": f"v{version}",
        "draft": draft,
        "prerelease": prerelease,
        "assets": [
            {"name": "Gyroflow-windows64.zip", "digest": "sha256:" + "0" * 64,
             "browser_download_url": "https://example.invalid/windows.zip"},
            {"name": DMG_NAME, "digest": f"sha256:{_digest(version)}",
             "browser_download_url": _dmg_url(version)},
        ],
    }


class PinnedGyroflow:
    """A temp copy of download-gyroflow.sh pinned at `pinned`, plus a releases
    fixture served in pages."""

    def __init__(self, root: Path, pinned: str):
        self.script = root / "download-gyroflow.sh"
        self.releases = root / "releases.json"
        shutil.copy(DOWNLOAD_GYROFLOW, self.script)
        text = re.sub(r'^VERSION=".*"$', f'VERSION="{pinned}"', self.script.read_text(), flags=re.M)
        self.script.write_text(text)

    def serve(self, *pages: list[dict]) -> None:
        self.releases.write_text("".join(json.dumps(page) for page in pages))

    def run(self, *args: str) -> subprocess.CompletedProcess:
        env = os.environ.copy()
        env["JETLAG_DOWNLOAD_GYROFLOW"] = str(self.script)
        env["JETLAG_GYROFLOW_RELEASES_FILE"] = str(self.releases)
        return subprocess.run([str(UPDATE_GYROFLOW), *args], capture_output=True, text=True, env=env)

    def pinned(self) -> str:
        match = re.search(r'^VERSION="(.*)"$', self.script.read_text(), flags=re.M)
        assert match
        return match.group(1)


@pytest.fixture
def pinned(tmp_path: Path) -> PinnedGyroflow:
    return PinnedGyroflow(tmp_path, pinned="1.5.4")


def offered(version: str) -> dict[str, str]:
    return {
        "pinned": "1.5.4", "candidate": version, "update_available": "true",
        "dmg_url": _dmg_url(version), "dmg_sha256": _digest(version),
    }


class TestCheck:
    """--check names the release the workflow should pin, with the DMG it must
    verify, and never rewrites download-gyroflow.sh."""

    def test_highest_release_in_pinned_major_is_the_candidate(self, pinned):
        """Releases come in any order across pages; the highest 1.x by version
        (not by list position or string order) is offered."""
        pinned.serve([release("1.6.3"), release("1.10.0")], [release("1.5.4"), release("1.9.2")])

        result = pinned.run("--check")

        assert _parse(result.stdout) == offered("1.10.0"), result.stderr
        assert pinned.pinned() == "1.5.4"

    def test_drafts_and_prereleases_are_never_taken(self, pinned):
        """An unpublished draft or a beta above the latest stable is skipped."""
        pinned.serve([release("1.8.0", draft=True), release("1.7.0-rc1", prerelease=True),
                      release("1.7.0", prerelease=True), release("1.6.3")])

        result = pinned.run("--check")

        assert _parse(result.stdout) == offered("1.6.3"), result.stderr

    def test_higher_major_is_held_and_pinned_major_still_considered(self, pinned):
        """A 2.x release is reported as held, never offered; the highest 1.x
        newer than the pin is still offered."""
        pinned.serve([release("2.0.0"), release("2.1.0"), release("1.6.3")])

        result = pinned.run("--check")

        assert _parse(result.stdout) == {**offered("1.6.3"), "major_held": "2.1.0"}, result.stderr

    def test_release_no_newer_than_pin_is_not_an_update(self, pinned):
        """When the pin is already the highest 1.x release there is nothing to
        bump."""
        pinned.serve([release("1.5.4"), release("1.4.9")])

        result = pinned.run("--check")

        assert _parse(result.stdout) == {
            "pinned": "1.5.4", "candidate": "1.5.4", "update_available": "false",
        }, result.stderr


class TestUpdate:
    """Without --check, an available update raises VERSION in
    download-gyroflow.sh, and nothing else in it."""

    def test_version_line_is_raised_to_candidate(self, pinned):
        """download-gyroflow.sh is left pinned to the candidate, otherwise
        unchanged."""
        pinned.serve([release("1.6.3"), release("2.0.0")])
        before = pinned.script.read_text()

        result = pinned.run()

        assert pinned.pinned() == "1.6.3", result.stderr
        assert pinned.script.read_text() == before.replace('VERSION="1.5.4"', 'VERSION="1.6.3"')

    def test_no_update_leaves_script_unchanged(self, pinned):
        """With only a held major newer than the pin, nothing is rewritten."""
        pinned.serve([release("1.5.4"), release("2.0.0")])
        before = pinned.script.read_text()

        pinned.run()

        assert pinned.script.read_text() == before
