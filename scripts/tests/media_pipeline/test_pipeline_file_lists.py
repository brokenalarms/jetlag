"""
Runs given a list of files and several sources: how the import's groups reach the
pipeline. The app lists a card's files, the user moves them into groups, and each
group is one run with its own --files-from list, --timezone and --group. So a run
must process exactly the listed files, refuse a list it cannot act on safely, and
archive a group's originals into a folder named for it on the card they came from.
"""

from datetime import datetime
from pathlib import Path

from helpers.pipeline import create_test_video, run_in_process


def write_list(path: Path, files: list[Path]) -> Path:
    path.write_text("".join(f"{f}\n" for f in files))
    return path


def organized(target: Path) -> list[str]:
    """The clip names the run put in the library, wherever their date folder is."""
    return sorted(p.name for p in target.rglob("*.mp4"))


def run(test_profile, sources, target, *extra):
    args = ["--profile", test_profile, "--target", str(target), "--timezone", "+0900"]
    for source in sources:
        args += ["--source", str(source)]
    return run_in_process(args + list(extra))


class TestFilesFrom:
    """--files-from replaces walking the sources with the files a group holds."""

    def test_only_listed_files_are_processed(self, temp_workspace, test_profile):
        """A card that crossed zones is imported as two groups: the run for one
        group must leave the other group's clips alone, or they'd get its zone."""
        source, target = temp_workspace["source"], temp_workspace["target"]
        for name in ["C0001.mp4", "C0002.mp4", "C0003.mp4"]:
            create_test_video(source / name)
        listed = write_list(temp_workspace["root"] / "japan.txt", [source / "C0001.mp4", source / "C0003.mp4"])

        result = run(test_profile, [source], target, "--files-from", str(listed), "--apply")

        assert result.returncode == 0, result.stderr
        assert organized(target) == ["C0001.mp4", "C0003.mp4"], \
            f"Actual: {organized(target)}, Expected: the listed clips only"

    def test_a_listed_file_under_no_source_is_refused(self, temp_workspace, test_profile):
        """Archiving works inside the source a file came from, so a file outside
        every --source has nowhere to be archived: the run refuses before touching anything."""
        source, target = temp_workspace["source"], temp_workspace["target"]
        stray = temp_workspace["root"] / "elsewhere" / "C0009.mp4"
        create_test_video(stray)
        create_test_video(source / "C0001.mp4")
        listed = write_list(temp_workspace["root"] / "list.txt", [source / "C0001.mp4", stray])

        result = run(test_profile, [source], target, "--files-from", str(listed), "--apply")

        assert result.returncode == 1, f"Actual: exit {result.returncode}, Expected: refused"
        assert organized(target) == [], f"Actual: {organized(target)}, Expected: nothing imported"

    def test_a_missing_listed_file_is_refused(self, temp_workspace, test_profile):
        """A list naming a file that is gone (card ejected, file removed) would
        silently import less than the group shown; the run refuses instead."""
        source, target = temp_workspace["source"], temp_workspace["target"]
        create_test_video(source / "C0001.mp4")
        listed = write_list(temp_workspace["root"] / "list.txt", [source / "C0001.mp4", source / "C0002.mp4"])

        result = run(test_profile, [source], target, "--files-from", str(listed), "--apply")

        assert result.returncode == 1, f"Actual: exit {result.returncode}, Expected: refused"
        assert organized(target) == [], f"Actual: {organized(target)}, Expected: nothing imported"


class TestSeveralSources:
    """Files from more than one card or folder in one run."""

    def test_every_source_is_imported_once(self, temp_workspace, test_profile):
        """Two cards added to one import are both processed; a folder given twice
        is walked once."""
        card_a, card_b = temp_workspace["source"], temp_workspace["root"] / "card-b"
        create_test_video(card_a / "C0001.mp4")
        create_test_video(card_b / "C0101.mp4")

        result = run(test_profile, [card_a, card_b, card_a], temp_workspace["target"], "--apply")

        assert result.returncode == 0, result.stderr
        assert organized(temp_workspace["target"]) == ["C0001.mp4", "C0101.mp4"], \
            f"Actual: {organized(temp_workspace['target'])}, Expected: both cards, once each"


class TestArchiveIntoGroupFolder:
    """With --files-from, archive-source files the group's originals into a folder
    named for the group, inside the source they came from, so a card that held
    Japan and Korea ends with Japan/ and Korea/ side by side."""

    def test_group_files_move_into_group_folder_on_the_card(self, temp_workspace, test_profile):
        source = temp_workspace["source"]
        (source / "CLIP").mkdir()
        for name in ["C0001.mp4", "C0002.mp4"]:
            create_test_video(source / "CLIP" / name)
        listed = write_list(temp_workspace["root"] / "japan.txt", [source / "CLIP" / "C0001.mp4"])

        result = run(test_profile, [source], temp_workspace["target"], "--files-from", str(listed),
                     "--group", "Japan", "--tasks", "archive-source", "--apply")

        assert result.returncode == 0, result.stderr
        assert (source / "Japan" / "CLIP" / "C0001.mp4").exists(), \
            "Expected: the listed clip under <source>/Japan/, keeping its path below the source"
        assert (source / "CLIP" / "C0002.mp4").exists(), \
            "Expected: the clip of another group left where it was"
        assert source.exists(), "Expected: the source folder itself is not renamed"

    def test_two_groups_end_side_by_side(self, temp_workspace, test_profile):
        """Running each group in turn, as the app does, groups the whole card."""
        source = temp_workspace["source"]
        create_test_video(source / "C0001.mp4")
        create_test_video(source / "C0002.mp4")
        japan = write_list(temp_workspace["root"] / "japan.txt", [source / "C0001.mp4"])
        korea = write_list(temp_workspace["root"] / "korea.txt", [source / "C0002.mp4"])

        for listed, group in [(japan, "Japan"), (korea, "Korea")]:
            result = run(test_profile, [source], temp_workspace["target"], "--files-from", str(listed),
                         "--group", group, "--tasks", "archive-source", "--apply")
            assert result.returncode == 0, result.stderr

        remaining = sorted(str(p.relative_to(source)) for p in source.rglob("*.mp4"))
        assert remaining == ["Japan/C0001.mp4", "Korea/C0002.mp4"], \
            f"Actual: {remaining}, Expected: each clip in its group's folder"

    def test_a_name_already_in_the_group_folder_is_left_and_reported(self, temp_workspace, test_profile):
        """Archiving never overwrites: a clip whose name is already taken in the
        group folder stays where it is, and the archive reports it."""
        source = temp_workspace["source"]
        create_test_video(source / "C0001.mp4")
        (source / "Japan").mkdir()
        (source / "Japan" / "C0001.mp4").write_bytes(b"an earlier clip")
        listed = write_list(temp_workspace["root"] / "japan.txt", [source / "C0001.mp4"])

        result = run(test_profile, [source], temp_workspace["target"], "--files-from", str(listed),
                     "--group", "Japan", "--tasks", "archive-source", "--apply")

        assert result.returncode == 0, result.stderr
        assert (source / "C0001.mp4").exists(), "Expected: the clip left in place"
        assert (source / "Japan" / "C0001.mp4").read_bytes() == b"an earlier clip", \
            "Expected: the file already there untouched"
        assert "Kept, already archived" in result.stderr, "Expected: the clash reported"

    def test_without_a_group_files_go_to_a_dated_folder(self, temp_workspace, test_profile):
        """A run with no --group still archives its files apart from the rest of the card."""
        source = temp_workspace["source"]
        create_test_video(source / "C0001.mp4")
        listed = write_list(temp_workspace["root"] / "list.txt", [source / "C0001.mp4"])

        result = run(test_profile, [source], temp_workspace["target"], "--files-from", str(listed),
                     "--tasks", "archive-source", "--apply")

        today = datetime.now().strftime("%Y-%m-%d")
        assert result.returncode == 0, result.stderr
        assert (source / f"copied {today}" / "C0001.mp4").exists(), \
            f"Expected: the clip under <source>/copied {today}/"

    def test_a_dry_run_moves_nothing(self, temp_workspace, test_profile):
        source = temp_workspace["source"]
        create_test_video(source / "C0001.mp4")
        listed = write_list(temp_workspace["root"] / "list.txt", [source / "C0001.mp4"])

        result = run(test_profile, [source], temp_workspace["target"], "--files-from", str(listed),
                     "--group", "Japan", "--tasks", "archive-source")

        assert result.returncode == 0, result.stderr
        assert (source / "C0001.mp4").exists() and not (source / "Japan").exists(), \
            "Expected: a preview leaves the card as it was"
