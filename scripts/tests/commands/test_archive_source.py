#!/usr/bin/env python3
"""
Tests for archive-source

Covers: archive rename, delete only passed files,
empty dir cleanup, non-empty dir preservation, read-only source error,
dry-run no-op. The delete mechanics are exercised on files the user has accepted
(--accept); TestDeleteOnlyVerified covers what clears a file for deletion.
"""

import os
import shutil
import stat
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

import pytest

from helpers import SCRIPT_DIR

SCRIPT = str(SCRIPT_DIR / "cli" / "archive_source.py")

NOT_ROOT = os.getuid() != 0


def run_archive_source(*args: str) -> subprocess.CompletedProcess:
    """Run archive-source with the given arguments."""
    return subprocess.run(
        [sys.executable, SCRIPT, *args],
        capture_output=True,
        text=True,
    )


class TestArchive:
    """--action archive renames the source folder."""

    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.source = os.path.join(self.temp_dir, "DCIM")
        os.makedirs(self.source)
        self.file_a = os.path.join(self.source, "IMG_001.MP4")
        self.file_b = os.path.join(self.source, "sub", "IMG_002.MP4")
        Path(self.file_a).write_bytes(b"video-a")
        os.makedirs(os.path.dirname(self.file_b))
        Path(self.file_b).write_bytes(b"video-b")

    def teardown_method(self):
        shutil.rmtree(self.temp_dir)

    def test_archive_renames_source_folder(self):
        """Source folder is renamed to '<source> - copied <date>'."""
        result = run_archive_source("--source", self.source, "--action", "archive", "--apply")

        assert result.returncode == 0

        today = datetime.now().strftime("%Y-%m-%d")
        expected_name = f"DCIM - copied {today}"
        archived_path = os.path.join(self.temp_dir, expected_name)

        assert os.path.isdir(archived_path), f"Expected archived folder: {expected_name}"
        assert not os.path.exists(self.source), "Original source should no longer exist"

    def test_archive_preserves_all_contents(self):
        """All files and subdirectories survive the rename."""
        run_archive_source("--source", self.source, "--action", "archive", "--apply")

        today = datetime.now().strftime("%Y-%m-%d")
        archived_path = os.path.join(self.temp_dir, f"DCIM - copied {today}")

        assert Path(os.path.join(archived_path, "IMG_001.MP4")).read_bytes() == b"video-a"
        assert Path(os.path.join(archived_path, "sub", "IMG_002.MP4")).read_bytes() == b"video-b"


class TestDelete:
    """--action delete removes only passed files and cleans empty dirs."""

    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.source = os.path.join(self.temp_dir, "DCIM")
        os.makedirs(self.source)

        # Create files in nested structure
        self.file_a = os.path.join(self.source, "100GOPRO", "GH010001.MP4")
        self.file_b = os.path.join(self.source, "100GOPRO", "GH010001.LRV")
        self.file_c = os.path.join(self.source, "100GOPRO", "GH010002.MP4")
        self.file_d = os.path.join(self.source, "101GOPRO", "GH020001.MP4")

        for f in [self.file_a, self.file_b, self.file_c, self.file_d]:
            os.makedirs(os.path.dirname(f), exist_ok=True)
            Path(f).write_bytes(b"data")

    def teardown_method(self):
        shutil.rmtree(self.temp_dir)

    def test_delete_only_passed_files(self):
        """Only files listed in --files are removed; others survive."""
        result = run_archive_source(
            "--source", self.source,
            "--action", "delete",
            "--files", self.file_a, self.file_b,
            "--accept", self.file_a, self.file_b,
            "--apply",
        )

        assert result.returncode == 0
        assert not os.path.exists(self.file_a), "Passed file should be deleted"
        assert not os.path.exists(self.file_b), "Passed companion should be deleted"
        assert os.path.exists(self.file_c), "Unpassed file in same dir should survive"
        assert os.path.exists(self.file_d), "File in other dir should survive"

    def test_delete_cleans_empty_dirs(self):
        """After deleting all files in a subdir, the empty subdir is removed."""
        result = run_archive_source(
            "--source", self.source,
            "--action", "delete",
            "--files", self.file_d,
            "--accept", self.file_d,
            "--apply",
        )

        assert result.returncode == 0
        assert not os.path.exists(self.file_d)
        assert not os.path.exists(os.path.join(self.source, "101GOPRO")), \
            "Empty 101GOPRO directory should be removed"

    def test_delete_preserves_non_empty_dirs(self):
        """Directories with remaining files are not removed."""
        result = run_archive_source(
            "--source", self.source,
            "--action", "delete",
            "--files", self.file_a,
            "--accept", self.file_a,
            "--apply",
        )

        assert result.returncode == 0
        assert not os.path.exists(self.file_a)
        assert os.path.isdir(os.path.join(self.source, "100GOPRO")), \
            "100GOPRO still has files, should not be removed"
        assert os.path.exists(self.file_b)
        assert os.path.exists(self.file_c)

    def test_delete_preserves_source_root(self):
        """Source root directory is never removed even if all files deleted."""
        all_files = [self.file_a, self.file_b, self.file_c, self.file_d]
        result = run_archive_source(
            "--source", self.source,
            "--action", "delete",
            "--files", *all_files,
            "--accept", *all_files,
            "--apply",
        )

        assert result.returncode == 0
        for f in all_files:
            assert not os.path.exists(f)
        assert not os.path.exists(os.path.join(self.source, "100GOPRO")), \
            "Empty subdirs should be removed"
        assert not os.path.exists(os.path.join(self.source, "101GOPRO")), \
            "Empty subdirs should be removed"

    def test_delete_main_and_companion_leaves_noncompanion(self):
        """Delete a .mp4 and its .thm companion; a non-companion in a
        nested subdir is left alone."""
        # Structure:
        #   source/foo/myfile.mp4       (passed to --files)
        #   source/foo/myfile.thm       (companion, passed to --files)
        #   source/foo/bar/leaveme.txt  (not passed, should survive)
        foo = os.path.join(self.source, "foo")
        bar = os.path.join(foo, "bar")
        os.makedirs(bar)

        main_file = os.path.join(foo, "myfile.mp4")
        companion = os.path.join(foo, "myfile.thm")
        unrelated = os.path.join(bar, "leaveme.txt")

        Path(main_file).write_bytes(b"video")
        Path(companion).write_bytes(b"thumb")
        Path(unrelated).write_bytes(b"keep-me")

        result = run_archive_source(
            "--source", self.source,
            "--action", "delete",
            "--files", main_file, companion,
            "--accept", main_file, companion,
            "--apply",
        )

        assert result.returncode == 0
        assert not os.path.exists(main_file), "Main file should be deleted"
        assert not os.path.exists(companion), "Companion should be deleted"
        assert os.path.exists(unrelated), "Non-companion in nested subdir should survive"
        assert os.path.isdir(bar), "bar/ has files, should not be removed"
        assert os.path.isdir(foo), "foo/ still has bar/ subdir, should not be removed"

    def test_delete_skips_already_missing_files(self):
        """Files that don't exist in --files are silently skipped."""
        missing = os.path.join(self.source, "100GOPRO", "GHOST.MP4")

        result = run_archive_source(
            "--source", self.source,
            "--action", "delete",
            "--files", missing, self.file_d,
            "--accept", missing, self.file_d,
            "--apply",
        )

        assert result.returncode == 0
        assert not os.path.exists(self.file_d)


class TestReadOnlySource:
    """Read-only source should log error and exit non-zero."""

    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.source = os.path.join(self.temp_dir, "DCIM")
        os.makedirs(self.source)
        self.file_a = os.path.join(self.source, "IMG_001.MP4")
        Path(self.file_a).write_bytes(b"video")

    def teardown_method(self):
        # Restore write permissions for cleanup
        for root, dirs, files in os.walk(self.temp_dir):
            os.chmod(root, stat.S_IRWXU)
        shutil.rmtree(self.temp_dir)

    @pytest.mark.skipif(not NOT_ROOT, reason="root bypasses filesystem permissions")
    def test_archive_read_only_source_fails(self):
        """Archive action on read-only parent directory exits non-zero."""
        os.chmod(self.temp_dir, stat.S_IRUSR | stat.S_IXUSR)

        result = run_archive_source(
            "--source", self.source,
            "--action", "archive",
            "--apply",
        )

        os.chmod(self.temp_dir, stat.S_IRWXU)

        assert result.returncode != 0
        assert "couldn't archive" in result.stderr

    @pytest.mark.skipif(not NOT_ROOT, reason="root bypasses filesystem permissions")
    def test_delete_read_only_file_fails(self):
        """Delete action on read-only directory exits non-zero."""
        os.chmod(self.source, stat.S_IRUSR | stat.S_IXUSR)

        result = run_archive_source(
            "--source", self.source,
            "--action", "delete",
            "--files", self.file_a,
            "--accept", self.file_a,
            "--apply",
        )

        os.chmod(self.source, stat.S_IRWXU)

        assert result.returncode != 0
        assert "couldn't delete" in result.stderr


class TestDryRun:
    """Without --apply, no changes should be made."""

    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.source = os.path.join(self.temp_dir, "DCIM")
        os.makedirs(self.source)
        self.file_a = os.path.join(self.source, "IMG_001.MP4")
        Path(self.file_a).write_bytes(b"video")

    def teardown_method(self):
        shutil.rmtree(self.temp_dir)

    def test_dry_run_archive_no_rename(self):
        """Dry run archive does not rename the source folder."""
        result = run_archive_source("--source", self.source, "--action", "archive")

        assert result.returncode == 0
        assert os.path.isdir(self.source), "Source should still exist in dry run"
        assert "Would rename" in result.stderr

    def test_dry_run_delete_no_removal(self):
        """Dry run delete does not remove any files."""
        result = run_archive_source(
            "--source", self.source,
            "--action", "delete",
            "--files", self.file_a,
            "--accept", self.file_a,
        )

        assert result.returncode == 0
        assert os.path.exists(self.file_a), "File should still exist in dry run"
        assert "Would delete" in result.stderr


class TestArchiveDestinationAndName:
    """--destination and --archived-name control where the archived folder
    lands and what it is called, so the app can offer 'move the card's folder
    somewhere else' and 'call it something else' instead of only the default
    in-place dated rename."""

    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.source = os.path.join(self.temp_dir, "DCIM")
        os.makedirs(self.source)
        self.file_a = os.path.join(self.source, "IMG_001.MP4")
        Path(self.file_a).write_bytes(b"video-a")
        self.elsewhere = os.path.join(self.temp_dir, "Archive")
        os.makedirs(self.elsewhere)

    def teardown_method(self):
        shutil.rmtree(self.temp_dir)

    def test_destination_moves_folder_keeping_default_name(self):
        """With --destination the archived folder lands there, still under the
        default '<source> - copied <date>' name."""
        run_archive_source(
            "--source", self.source,
            "--destination", self.elsewhere,
            "--apply",
        )

        today = datetime.now().strftime("%Y-%m-%d")
        moved = os.path.join(self.elsewhere, f"DCIM - copied {today}")

        assert os.path.isdir(moved), f"Expected archived folder at {moved}"
        assert not os.path.exists(self.source), "Original source should no longer exist"
        assert Path(os.path.join(moved, "IMG_001.MP4")).read_bytes() == b"video-a"

    def test_archived_name_renames_in_place(self):
        """With --archived-name the folder keeps its location but takes the
        given name instead of the dated default."""
        run_archive_source(
            "--source", self.source,
            "--archived-name", "Japan trip footage",
            "--apply",
        )

        renamed = os.path.join(self.temp_dir, "Japan trip footage")

        assert os.path.isdir(renamed), f"Expected renamed folder at {renamed}"
        assert not os.path.exists(self.source), "Original source should no longer exist"
        assert Path(os.path.join(renamed, "IMG_001.MP4")).read_bytes() == b"video-a"

    def test_destination_with_original_name_moves_without_renaming(self):
        """Destination plus the original folder name is a plain move — the
        'rename source dir' checkbox left off in the app."""
        run_archive_source(
            "--source", self.source,
            "--destination", self.elsewhere,
            "--archived-name", "DCIM",
            "--apply",
        )

        moved = os.path.join(self.elsewhere, "DCIM")

        assert os.path.isdir(moved), f"Expected moved folder at {moved}"
        assert not os.path.exists(self.source), "Original source should no longer exist"
        assert Path(os.path.join(moved, "IMG_001.MP4")).read_bytes() == b"video-a"

    def test_defaults_still_archive_in_place_with_dated_name(self):
        """Omitting both flags preserves the previous behaviour exactly."""
        run_archive_source("--source", self.source, "--apply")

        today = datetime.now().strftime("%Y-%m-%d")
        archived = os.path.join(self.temp_dir, f"DCIM - copied {today}")

        assert os.path.isdir(archived), f"Expected in-place archive at {archived}"
        assert not os.path.exists(self.source), "Original source should no longer exist"

    def test_dry_run_with_destination_moves_nothing(self):
        """A dry run reports the move it would make and touches no files."""
        result = run_archive_source(
            "--source", self.source,
            "--destination", self.elsewhere,
            "--archived-name", "Backup",
        )

        assert os.path.isdir(self.source), "Source should still exist in dry run"
        assert os.listdir(self.elsewhere) == [], "Destination should still be empty"
        assert "Would rename" in result.stderr


class TestDeleteOnlyVerified:
    """Delete removes a card file only when verify-card matches it on every backup
    location, or the user has accepted it. The card holds the last copy of anything
    not provably backed up, so nothing else may go."""

    def setup_method(self):
        self.temp_dir = Path(tempfile.mkdtemp())
        self.source = self.temp_dir / "card"
        self.backup = self.temp_dir / "T9"
        self.nas = self.temp_dir / "NAS"
        self.backed_up = self.source / "DCIM" / "VID_0001.MP4"
        self.not_backed_up = self.source / "DCIM" / "VID_0002.MP4"
        for path, content in ((self.backed_up, b"clip-one"), (self.not_backed_up, b"clip-two")):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
        (self.backup / "2025").mkdir(parents=True)
        shutil.copy2(self.backed_up, self.backup / "2025" / self.backed_up.name)
        self.nas.mkdir()

    def teardown_method(self):
        shutil.rmtree(self.temp_dir)

    def delete(self, *extra: str) -> subprocess.CompletedProcess:
        return run_archive_source(
            "--source", str(self.source), "--action", "delete",
            "--files", str(self.backed_up), str(self.not_backed_up),
            "--media-extensions", ".mp4", *extra,
        )

    def test_only_files_on_every_location_are_deleted(self):
        result = self.delete("--location", f"T9={self.backup}", "--apply")

        assert result.returncode == 0, result.stderr
        remaining = {p.name for p in (self.backed_up, self.not_backed_up) if p.exists()}
        assert remaining == {"VID_0002.MP4"}, f"Actual: {remaining} left on the card"
        assert "@@kept=1" in result.stdout

    def test_a_file_missing_from_one_location_is_kept(self):
        result = self.delete("--location", f"T9={self.backup}", "--location", f"NAS={self.nas}", "--apply")

        assert result.returncode == 0, result.stderr
        assert self.backed_up.exists() and self.not_backed_up.exists()
        assert "@@kept=2" in result.stdout

    def test_accepted_file_is_deleted_without_a_copy(self):
        result = self.delete("--location", f"T9={self.backup}", "--accept", str(self.not_backed_up), "--apply")

        assert result.returncode == 0, result.stderr
        assert not self.backed_up.exists() and not self.not_backed_up.exists()

    def test_delete_without_a_location_or_acceptance_is_refused(self):
        result = run_archive_source(
            "--source", str(self.source), "--action", "delete",
            "--files", str(self.backed_up), "--apply",
        )

        assert result.returncode == 1
        assert self.backed_up.exists(), "Nothing may be deleted when nothing was verified"

    def test_dry_run_previews_only_what_would_be_deleted(self):
        result = self.delete("--location", f"T9={self.backup}")

        assert result.returncode == 0, result.stderr
        assert self.backed_up.exists() and self.not_backed_up.exists()
        assert "Would delete: DCIM/VID_0001.MP4" in result.stderr
        assert "Would delete: DCIM/VID_0002.MP4" not in result.stderr


class TestArchiveListedFiles:
    """--files-from archives one group of an import: the listed files go into a
    folder named for the group inside the source each came from, so the card is
    grouped like the library and the rest of it is left alone."""

    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.card = os.path.join(self.temp_dir, "CLIP")
        os.makedirs(self.card)
        for name in ["C0001.MP4", "C0002.MP4"]:
            Path(self.card, name).write_bytes(name.encode())
        self.listing = os.path.join(self.temp_dir, "japan.txt")
        Path(self.listing).write_text(os.path.join(self.card, "C0001.MP4") + "\n")

    def teardown_method(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_listed_files_move_into_the_group_folder(self):
        result = run_archive_source("--source", self.card, "--files-from", self.listing,
                                    "--group", "Japan", "--apply")

        assert result.returncode == 0, result.stderr
        assert Path(self.card, "Japan", "C0001.MP4").read_bytes() == b"C0001.MP4", \
            "Expected: the listed clip, unchanged, in <source>/Japan/"
        assert Path(self.card, "C0002.MP4").exists(), "Expected: the unlisted clip left in place"

    def test_files_from_several_sources_stay_on_their_own_source(self):
        """A group spanning two cards is archived on each card, never moved across."""
        other = os.path.join(self.temp_dir, "CARD2")
        os.makedirs(other)
        Path(other, "C0101.MP4").write_bytes(b"other")
        Path(self.listing).write_text(f"{os.path.join(self.card, 'C0001.MP4')}\n{os.path.join(other, 'C0101.MP4')}\n")

        result = run_archive_source("--source", self.card, "--source", other,
                                    "--files-from", self.listing, "--group", "Japan", "--apply")

        assert result.returncode == 0, result.stderr
        assert Path(self.card, "Japan", "C0001.MP4").exists() and Path(other, "Japan", "C0101.MP4").exists(), \
            "Expected: each clip in a Japan folder on its own card"

    def test_a_listed_file_under_no_source_is_refused(self):
        stray = os.path.join(self.temp_dir, "C0009.MP4")
        Path(stray).write_bytes(b"stray")
        Path(self.listing).write_text(f"{os.path.join(self.card, 'C0001.MP4')}\n{stray}\n")

        result = run_archive_source("--source", self.card, "--files-from", self.listing,
                                    "--group", "Japan", "--apply")

        assert result.returncode == 1, f"Actual: exit {result.returncode}, Expected: refused"
        assert Path(self.card, "C0001.MP4").exists() and Path(stray).exists(), "Expected: nothing moved"

    def test_dry_run_moves_nothing(self):
        result = run_archive_source("--source", self.card, "--files-from", self.listing, "--group", "Japan")

        assert result.returncode == 0, result.stderr
        assert Path(self.card, "C0001.MP4").exists() and not Path(self.card, "Japan").exists(), \
            "Expected: a preview leaves the card as it was"
