"""
lib/command_line.py holds what every script's command line shares: the timezone flags and
how they resolve, and the SIGINT/SIGTERM handling. One implementation is what keeps
media-pipeline and fix-media-timestamp accepting the same --timezone values, and
every script shutting exiftool down on Cancel.
"""

import signal
import subprocess
import sys

import pytest

from helpers.media import create_test_video
from lib.command_line import (
    LocationHasSeveralZones,
    UnknownLocation,
    UnknownTimezone,
    attach_negative_option_values,
    interrupt_handler,
    resolve_timezone,
)
from helpers import SCRIPT_DIR
from lib.exiftool import exiftool



class TestResolveTimezone:
    """Both scripts resolve --timezone and their location flag through this."""

    @pytest.mark.parametrize("value", ["+0800", "+08:00", "-05:00", "-0500", "0800", "Asia/Tokyo"])
    def test_every_accepted_form_passes_through(self, value):
        assert resolve_timezone(value, None) == value

    def test_unknown_zone_name_is_refused(self):
        with pytest.raises(UnknownTimezone):
            resolve_timezone("Pacific/Atlantis", None)

    def test_timezone_wins_over_location(self):
        assert resolve_timezone("+09:00", "TW") == "+09:00"

    def test_location_resolves_by_code_and_by_name(self):
        assert resolve_timezone(None, "TW") == "Asia/Taipei"
        assert resolve_timezone(None, "Taiwan") == "Asia/Taipei"

    def test_a_country_with_several_zones_is_refused_with_the_list(self):
        with pytest.raises(LocationHasSeveralZones) as refusal:
            resolve_timezone(None, "NZ")
        assert refusal.value.zones == ["Pacific/Auckland", "Pacific/Chatham"]

    def test_unknown_location_is_refused(self):
        with pytest.raises(UnknownLocation):
            resolve_timezone(None, "Atlantis")

    def test_neither_given_is_none(self):
        assert resolve_timezone(None, None) is None


class TestLocationFlag:
    """--country and --location as each command handles them."""

    @pytest.mark.parametrize("taken, offset", [
        ("2025:01:15 10:00:00", "+00:00"),
        ("2025:07:15 10:00:00", "+01:00"),
    ])
    def test_each_file_gets_its_own_seasons_offset(self, tmp_path, taken, offset):
        """A winter and a summer clip from one country must not share an offset."""
        video = tmp_path / "clip.mp4"
        create_test_video(video, DateTimeOriginal=taken)

        subprocess.run(
            [str(SCRIPT_DIR / "fix-media-timestamp.sh"), str(video), "--country", "GB", "--apply"],
            capture_output=True, check=True)

        written = exiftool.read_tags(str(video), ["Keys:CreationDate"])["CreationDate"]
        assert written == f"{taken}{offset}"

    @pytest.mark.parametrize("command", ["fix-media-timestamp", "media-pipeline"])
    def test_several_zones_stop_the_run_and_are_listed(self, tmp_path, command):
        source = tmp_path / "source"
        video = source / "clip.mp4"
        create_test_video(video)
        before = video.read_bytes()
        if command == "fix-media-timestamp":
            args = [str(video), "--country", "NZ"]
        else:
            args = ["--source", str(source), "--target", str(tmp_path / "ready"),
                    "--extensions", ".mp4", "--location", "NZ"]

        result = subprocess.run(
            [str(SCRIPT_DIR / f"{command}.sh"), *args, "--apply"],
            capture_output=True, text=True)

        assert result.returncode != 0
        assert "Pacific/Auckland, Pacific/Chatham" in result.stderr
        assert video.read_bytes() == before
        assert not (tmp_path / "ready").exists()


def test_negative_offsets_are_attached_to_their_flag():
    """argparse before 3.13 reads '-05:00' as a flag; both scripts rewrite it first."""
    argv = ["--timezone", "-05:00", "--time-offset", "-60", "file.mp4"]
    assert attach_negative_option_values(argv) == ["--timezone=-05:00", "--time-offset=-60", "file.mp4"]


class TestInterruptHandler:
    """Every script's Cancel closes exiftool, then cleans up, then exits 128+signal."""

    @pytest.mark.parametrize("sig", [signal.SIGINT, signal.SIGTERM], ids=["sigint", "sigterm"])
    def test_closes_exiftool_runs_cleanup_and_exits(self, monkeypatch, sig):
        order = []
        monkeypatch.setattr(exiftool, "close", lambda: order.append("close"))
        handler = interrupt_handler(lambda: order.append("cleanup"))

        with pytest.raises(SystemExit) as exit_info:
            handler(sig, None)

        assert exit_info.value.code == 128 + sig
        assert order == ["close", "cleanup"], \
            f"Actual: {order}, Expected: exiftool closed before cleanup runs"


class TestScriptsAcceptTheSameTimezones:
    """The pipeline used to accept only +HHMM while fix-media-timestamp also took
    +HH:MM; a value one accepted the other refused."""

    def _pipeline(self, tmp_path, timezone):
        source = tmp_path / "source"
        create_test_video(source / "clip.mp4", **{"QuickTime:CreateDate": "2025:06:17 23:25:21"})
        return subprocess.run(
            [sys.executable, str(SCRIPT_DIR / "cli" / "media_pipeline.py"),
             "--source", str(source), "--target", str(tmp_path / "target"),
             "--extensions", ".mp4", "--tasks", "--timezone", timezone],
            capture_output=True, text=True, stdin=subprocess.DEVNULL,
        )

    @pytest.mark.parametrize("timezone, corrected", [
        ("+08:00", "2025:06:18 07:25:21+08:00"),
        ("-05:00", "2025:06:17 18:25:21-05:00"),
    ])
    def test_pipeline_accepts_colon_and_western_offsets(self, tmp_path, timezone, corrected):
        result = self._pipeline(tmp_path, timezone)

        assert result.returncode == 0, result.stderr
        events = [line for line in result.stdout.splitlines() if '"timestamp_result"' in line]
        assert len(events) == 1 and f'"corrected_time": "{corrected}"' in events[0], \
            f"Actual: {events}, Expected: corrected_time {corrected}"

    def test_fix_media_timestamp_refuses_an_unknown_zone_without_a_traceback(self, tmp_path):
        video = tmp_path / "clip.mp4"
        create_test_video(video)

        result = subprocess.run(
            [sys.executable, str(SCRIPT_DIR / "cli" / "fix_media_timestamp.py"), str(video),
             "--timezone", "Pacific/Atlantis"],
            capture_output=True, text=True,
        )

        assert result.returncode == 1
        assert "unknown timezone" in result.stderr.lower()
        assert "Traceback" not in result.stderr, result.stderr
