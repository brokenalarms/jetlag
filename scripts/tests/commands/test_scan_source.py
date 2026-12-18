#!/usr/bin/env python3
"""
Tests for scan-source, which tells the app how much media a source holds and
whether its filenames carry dates, so the app keeps no copy of that logic.
"""

import json
import subprocess
import sys
from pathlib import Path

from helpers import SCRIPT_DIR



def scan(path, *args) -> dict:
    result = subprocess.run([sys.executable, str(SCRIPT_DIR / "cli" / "scan_source.py"), str(path), *args],
                            capture_output=True, text=True, cwd=SCRIPT_DIR)
    assert result.returncode == 0, result.stderr
    return json.loads(result.stdout)


def touch(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"")


def test_count_includes_any_case_extension(tmp_path):
    """A card with .MP4 and .mp4 clips reports every one in the Run count."""
    touch(tmp_path / "a.MP4")
    touch(tmp_path / "sub" / "b.mp4")
    touch(tmp_path / "notes.txt")

    found = scan(tmp_path, "--extensions", ".mp4", "--count")

    assert found == {"media_files": 2}, f"Actual: {found}, Expected: 2 media files"


def test_count_excludes_hidden_files(tmp_path):
    """exFAT ._ companions are not clips and must not inflate the count."""
    touch(tmp_path / "a.mp4")
    touch(tmp_path / "._a.mp4")

    found = scan(tmp_path, "--extensions", ".mp4", "--count")

    assert found == {"media_files": 1}, f"Actual: {found}, Expected: hidden file excluded"


def test_dated_filename_is_reported(tmp_path):
    """A source whose clips are named with a date lets the app offer filename timestamps."""
    touch(tmp_path / "plain.mp4")
    touch(tmp_path / "VID_20240315_101500.mp4")

    found = scan(tmp_path, "--extensions", ".mp4", "--timestamped-names")

    assert found == {"has_timestamped_names": True}, f"Actual: {found}, Expected: True"


def test_undated_filenames_are_reported(tmp_path):
    """A source with no dated names reports false."""
    touch(tmp_path / "plain.mp4")
    touch(tmp_path / "C0001.mp4")

    found = scan(tmp_path, "--extensions", ".mp4", "--timestamped-names")

    assert found == {"has_timestamped_names": False}, f"Actual: {found}, Expected: False"


def test_missing_path_exits_with_error(tmp_path):
    """A source that was removed fails loudly rather than reporting zero."""
    result = subprocess.run([sys.executable, str(SCRIPT_DIR / "cli" / "scan_source.py"), str(tmp_path / "gone"),
                             "--extensions", ".mp4", "--count"],
                            capture_output=True, text=True, cwd=SCRIPT_DIR)
    assert result.returncode == 1 and "does not exist" in result.stderr


def scan_list(*args) -> list[dict]:
    result = subprocess.run([sys.executable, str(SCRIPT_DIR / "cli" / "scan_source.py"), *map(str, args)],
                            capture_output=True, text=True, cwd=SCRIPT_DIR)
    assert result.returncode == 0, result.stderr
    return [json.loads(line) for line in result.stdout.splitlines()]


def test_list_is_in_camera_order(tmp_path):
    """The app shows files in the order the camera numbered them, so the clips of
    one place sit together: C0999 comes before C1000, which plain text order breaks
    only when counters differ in length, as GOPR9 and GOPR10 do."""
    for name in ["GOPR10.mp4", "GOPR9.mp4", "GOPR100.mp4"]:
        touch(tmp_path / name)

    names = [r["name"] for r in scan_list(tmp_path, "--extensions", ".mp4", "--list")]

    assert names == ["GOPR9.mp4", "GOPR10.mp4", "GOPR100.mp4"], \
        f"Actual: {names}, Expected: counters compared as numbers"


def test_list_takes_folders_and_files_and_lists_each_file_once(tmp_path):
    """The import adds any mix of folders and files; a file added on its own and
    again through its folder must appear once, or it would be imported twice.
    Sources keep the order they were added in."""
    card, desktop = tmp_path / "card", tmp_path / "desktop"
    touch(card / "C0002.MP4")
    touch(card / "C0001.MP4")
    touch(desktop / "C0401.MP4")

    records = scan_list(desktop / "C0401.MP4", card, card / "C0001.MP4",
                        "--extensions", ".mp4", "--list")

    assert [r["name"] for r in records] == ["C0401.MP4", "C0001.MP4", "C0002.MP4"], \
        f"Actual: {[r['name'] for r in records]}, Expected: each file once, sources in order"


def test_list_reports_path_name_and_size_only(tmp_path):
    """The list carries what the app shows and nothing read from inside the file:
    no date, which may be the very thing that is wrong."""
    (tmp_path / "C0001.MP4").write_bytes(b"x" * 1234)

    records = scan_list(tmp_path, "--extensions", ".mp4", "--list")

    assert records == [{"path": str(tmp_path / "C0001.MP4"), "name": "C0001.MP4", "size": 1234}], \
        f"Actual: {records}, Expected: path, name and size"


def test_list_skips_other_extensions_and_hidden_files(tmp_path):
    """A file of another type, given directly or in a folder, is not media for this profile."""
    touch(tmp_path / "C0001.MP4")
    touch(tmp_path / "._C0001.MP4")
    touch(tmp_path / "C0001.XML")

    records = scan_list(tmp_path, tmp_path / "C0001.XML", "--extensions", ".mp4", "--list")

    assert [r["name"] for r in records] == ["C0001.MP4"], f"Actual: {records}, Expected: the clip only"
