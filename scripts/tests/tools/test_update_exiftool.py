"""Tests for scripts/tools/update-exiftool.sh, which the weekly exiftool-bump
workflow runs to decide whether a newer ExifTool production release exists and
to replace the vendored copy with it.

exiftool.org is never contacted: the history page, checksums and tarball are
served from local fixture files through the script's file:// URL overrides, and
the vendored copy it reads and replaces is a stand-in in a temp tools dir."""

from __future__ import annotations

import hashlib
import os
import subprocess
import tarfile
from pathlib import Path

import pytest

from helpers import SCRIPT_DIR

UPDATE_EXIFTOOL = SCRIPT_DIR / "tools" / "update-exiftool.sh"


def _production_line(version: str) -> str:
    return (
        "The most recent production release is "
        f'<a href="https://sourceforge.net/projects/exiftool/files/Image-ExifTool-{version}.tar.gz/download">'
        f"Version {version}</a>"
    )


def _history_page(production: str, newest_entry: str | None = None) -> str:
    entries = [newest_entry or production, production]
    headings = "\n".join(f'<a name="v{v}"><b>{v}</b></a>' for v in entries)
    return f"<html><body>\n<p>{_production_line(production)}</p>\n{headings}\n</body></html>\n"


def _parse(stdout: str) -> dict[str, str]:
    return dict(
        line[2:].split("=", 1)
        for line in stdout.splitlines()
        if line.startswith("@@") and "=" in line
    )


class VendoredExifTool:
    """A temp scripts/tools with a stand-in exiftool reporting `pinned`, plus
    fixture files for everything the script fetches."""

    def __init__(self, root: Path, pinned: str):
        self.root = root
        self.tools = root / "tools"
        self.fixtures = root / "fixtures"
        self.tools.mkdir()
        self.fixtures.mkdir()
        self.pinned = pinned
        self._write_exiftool(self.tools / "exiftool", pinned)
        (self.tools / "lib").mkdir()
        (self.tools / "lib" / "Image").mkdir()
        (self.tools / "lib" / "Image" / "ExifTool.pm").write_text(f"# ExifTool {pinned}\n")
        (self.tools / "README").write_text(
            f"exiftool   Perl script + lib/.\n           Currently v{pinned}. To update: run update-exiftool.sh.\n"
        )

    @staticmethod
    def _write_exiftool(path: Path, version: str) -> None:
        path.write_text(f'#!/bin/bash\n[ "$1" = "-ver" ] && echo "{version}"\n')
        path.chmod(0o755)

    def serve_history(self, production: str, newest_entry: str | None = None) -> None:
        (self.fixtures / "history.html").write_text(_history_page(production, newest_entry))

    def serve_release(self, version: str, checksum: str | None = None) -> None:
        """Build Image-ExifTool-<version>.tar.gz and list it in checksums.txt,
        with its real sha256 unless `checksum` overrides it."""
        build = self.root / "build" / f"Image-ExifTool-{version}"
        (build / "lib" / "Image").mkdir(parents=True)
        self._write_exiftool(build / "exiftool", version)
        (build / "lib" / "Image" / "ExifTool.pm").write_text(f"# ExifTool {version}\n")
        tarball = self.fixtures / f"Image-ExifTool-{version}.tar.gz"
        with tarfile.open(tarball, "w:gz") as tar:
            tar.add(build, arcname=build.name)
        digest = checksum or hashlib.sha256(tarball.read_bytes()).hexdigest()
        (self.fixtures / "checksums.txt").write_text(
            f"SHA1(Image-ExifTool-{version}.tar.gz)= {'0' * 40}\n"
            f"SHA2-256(Image-ExifTool-{version}.tar.gz)= {digest}\n"
        )

    def run(self, *args: str) -> subprocess.CompletedProcess:
        env = os.environ.copy()
        env["JETLAG_EXIFTOOL_TOOLS_DIR"] = str(self.tools)
        env["JETLAG_EXIFTOOL_HISTORY_URL"] = (self.fixtures / "history.html").as_uri()
        env["JETLAG_EXIFTOOL_CHECKSUMS_URL"] = (self.fixtures / "checksums.txt").as_uri()
        env["JETLAG_EXIFTOOL_DOWNLOAD_BASE_URL"] = self.fixtures.as_uri()
        return subprocess.run(
            [str(UPDATE_EXIFTOOL), *args], capture_output=True, text=True, env=env,
        )

    def state(self) -> dict[str, str]:
        """The vendored copy's observable contents: what exiftool -ver says,
        the lib module and the README."""
        version = subprocess.run(
            [str(self.tools / "exiftool"), "-ver"], capture_output=True, text=True,
        ).stdout.strip()
        return {
            "exiftool -ver": version,
            "lib": (self.tools / "lib" / "Image" / "ExifTool.pm").read_text(),
            "README": (self.tools / "README").read_text(),
        }


@pytest.fixture
def vendored(tmp_path: Path) -> VendoredExifTool:
    return VendoredExifTool(tmp_path, pinned="13.65")


class TestCheck:
    """--check reports pinned / latest / update_available so the workflow can
    decide whether to open a bump PR, and never touches the vendored copy."""

    def test_newer_production_release_in_same_major_is_an_update(self, vendored):
        """A newer 13.x production release is offered as an update."""
        vendored.serve_history("13.70")
        before = vendored.state()

        result = vendored.run("--check")

        assert _parse(result.stdout) == {
            "pinned": "13.65", "latest": "13.70", "update_available": "true",
        }, f"stderr: {result.stderr}"
        assert vendored.state() == before

    def test_equal_version_is_not_an_update(self, vendored):
        """When the vendored copy is already the latest production release,
        there is nothing to bump."""
        vendored.serve_history("13.65")

        result = vendored.run("--check")

        assert _parse(result.stdout) == {
            "pinned": "13.65", "latest": "13.65", "update_available": "false",
        }, f"stderr: {result.stderr}"

    def test_development_release_above_production_is_never_taken(self, vendored):
        """The history page lists development releases above the production one;
        only the version on the 'most recent production release' line counts."""
        vendored.serve_history("13.70", newest_entry="13.74")

        result = vendored.run("--check")

        assert _parse(result.stdout) == {
            "pinned": "13.65", "latest": "13.70", "update_available": "true",
        }, f"stderr: {result.stderr}"

    def test_production_release_in_higher_major_is_held(self, vendored):
        """A new major version may change behaviour the pipeline relies on, so it
        is never offered automatically; it is reported as held instead."""
        vendored.serve_history("14.01")

        result = vendored.run("--check")

        assert _parse(result.stdout) == {
            "pinned": "13.65", "latest": "14.01", "update_available": "false",
            "major_held": "14.01",
        }, f"stderr: {result.stderr}"


class TestUpdate:
    """Without --check, an available update replaces exiftool, lib/ and the
    README version — but only from a tarball whose sha256 exiftool.org lists."""

    def test_verified_tarball_replaces_vendored_copy(self, vendored):
        """A tarball matching checksums.txt becomes the vendored exiftool."""
        vendored.serve_history("13.70")
        vendored.serve_release("13.70")

        result = vendored.run()

        assert vendored.state() == {
            "exiftool -ver": "13.70",
            "lib": "# ExifTool 13.70\n",
            "README": "exiftool   Perl script + lib/.\n           Currently v13.70. To update: run update-exiftool.sh.\n",
        }, f"stderr: {result.stderr}"

    def test_checksum_mismatch_changes_nothing(self, vendored):
        """A tarball that does not match checksums.txt is rejected: the script
        fails and the vendored copy is left as it was."""
        vendored.serve_history("13.70")
        vendored.serve_release("13.70", checksum="f" * 64)
        before = vendored.state()

        result = vendored.run()

        assert result.returncode != 0
        assert vendored.state() == before

    def test_higher_major_is_not_downloaded(self, vendored):
        """A held major is never installed, even without --check."""
        vendored.serve_history("14.01")
        vendored.serve_release("14.01")
        before = vendored.state()

        vendored.run()

        assert vendored.state() == before
