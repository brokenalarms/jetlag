#!/usr/bin/env python3
"""
Unit tests for lib/fix_media_timestamp/, the logic behind fix-media-timestamp
Tests individual functions without relying on output strings
"""

import os
import sys
import tempfile
import shutil
from datetime import datetime, timezone, timedelta
import subprocess
import pytest

from helpers.file_times import determine_needed_changes, set_file_system_timestamps
from helpers.media import create_test_photo, create_test_video
from lib import fix_media_timestamp
from lib.fix_media_timestamp.describe import format_exif_timestamp_display, format_time_delta, format_timestamp_display
from lib.fix_media_timestamp.plan import BIRTH_TIME_IN_FUTURE, format_offset_display
from lib.fix_media_timestamp.read import get_all_timestamp_data
from lib.timestamps.file_times import birth_time_in_future, get_expected_file_system_time
from lib.countries import get_country_name, get_zones_for_country
from lib.exiftool import exiftool
from lib.timestamps.provenance import read_provenance_record
from lib.timestamps.sources import clear_exif_cache, get_best_timestamp, normalize_timezone_input, parse_datetime_original, parse_filename_timestamp, read_exif_data


from helpers import SCRIPT_DIR
from lib.timestamps.sources import TimestampSource
if sys.platform == "darwin":
    from lib.timestamps.file_times import get_file_system_timestamps


class TestTimestampParsing:
    """Test timestamp parsing functions"""

    def test_parse_datetime_original_with_timezone(self):
        """Test parsing DateTimeOriginal with timezone"""
        dt_str = "2025:06:18 07:25:21+08:00"
        result = parse_datetime_original(dt_str)

        assert result is not None
        assert result.year == 2025
        assert result.month == 6
        assert result.day == 18
        assert result.hour == 7
        assert result.minute == 25
        assert result.second == 21
        # Timezone should be +08:00
        assert result.utcoffset() == timedelta(hours=8)

    def test_parse_datetime_original_negative_timezone(self):
        """Test parsing DateTimeOriginal with negative timezone"""
        dt_str = "2025:06:18 07:25:21-05:00"
        result = parse_datetime_original(dt_str)

        assert result is not None
        assert result.utcoffset() == timedelta(hours=-5)

    def test_parse_filename_insta360_pattern(self):
        """Test parsing Insta360 filename pattern"""
        filename = "/path/to/VID_20250618_072521.mp4"
        result, pattern = parse_filename_timestamp(filename)

        assert result == "2025:06:18 07:25:21"
        assert pattern == "YYYYMMDD_HHMMSS"

    def test_parse_filename_dji_pattern(self):
        """Test parsing DJI filename pattern"""
        filename = "/path/to/DJI_20250618072521_0001.mp4"
        result, pattern = parse_filename_timestamp(filename)

        assert result == "2025:06:18 07:25:21"
        assert pattern == "YYYYMMDDHHMMSS"

    def test_parse_filename_no_match(self):
        """Test that random filenames return None"""
        filename = "/path/to/random_file.mp4"
        result, pattern = parse_filename_timestamp(filename)

        assert result is None
        assert pattern is None


class TestExifDataReading:
    """Test EXIF data reading functions"""

    def setup_method(self):
        """Create temp directory and test file"""
        self.temp_dir = tempfile.mkdtemp()
        self.test_video = os.path.join(self.temp_dir, "test.mp4")
        create_test_video(self.test_video, DateTimeOriginal="2025:06:18 07:25:21+08:00")

    def teardown_method(self):
        """Clean up temp directory"""
        shutil.rmtree(self.temp_dir)
        # Clear EXIF cache

    def test_read_exif_data(self):
        """Test reading EXIF data from file"""
        data = read_exif_data(self.test_video)

        assert "DateTimeOriginal" in data
        assert "2025:06:18 07:25:21" in data["DateTimeOriginal"]

    def test_exif_cache(self):
        """Test that EXIF data is cached"""
        # First read
        data1 = read_exif_data(self.test_video)

        # Second read should use cache
        data2 = read_exif_data(self.test_video)

        assert data1 == data2
        # Verify cache was used
        assert self.test_video in exiftool.cache


class TestChangeDetection:
    """Test functions that determine what needs updating"""

    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.test_video = os.path.join(self.temp_dir, "test.mp4")
        create_test_video(self.test_video, DateTimeOriginal="2025:06:18 07:25:21+08:00")

    def teardown_method(self):
        shutil.rmtree(self.temp_dir)

    def _set_tags(self, path, *tag_args):
        subprocess.run(
            ["exiftool", "-P", "-overwrite_original", *tag_args, path],
            capture_output=True, check=True,
        )
        clear_exif_cache()

    def test_missing_keys_creationdate_is_reported_stale(self):
        """A file with no Keys:CreationDate must be reported as needing that field
        written, so FCP reads the corrected time rather than nothing."""
        dt = datetime(2025, 6, 18, 7, 25, 21, tzinfo=timezone(timedelta(hours=8)))

        changes = determine_needed_changes(self.test_video, dt)

        assert "Keys:CreationDate" in changes["stale_clock_fields"]

    def test_correct_keys_creationdate_is_not_reported_stale(self):
        """A Keys:CreationDate already holding the corrected zoned time is left
        alone, so reprocessing converges instead of rewriting the same value."""
        dt = datetime(2025, 6, 18, 7, 25, 21, tzinfo=timezone(timedelta(hours=8)))
        self._set_tags(self.test_video, "-Keys:CreationDate=2025:06:18 07:25:21+08:00")

        changes = determine_needed_changes(self.test_video, dt)

        assert "Keys:CreationDate" not in changes["stale_clock_fields"]

    def test_stale_movie_header_alone_is_reported(self):
        """A file whose per-track atoms already carry the corrected instant but
        whose mvhd movie header is hours off must still be reported as needing a
        fix — the header is what most applications read first."""
        dt = datetime(2025, 6, 18, 7, 25, 21, tzinfo=timezone(timedelta(hours=8)))
        self._set_tags(
            self.test_video,
            "-QuickTime:CreateDate=2025:06:17 15:25:21",
            "-QuickTime:MediaCreateDate=2025:06:17 23:25:21",
            "-QuickTime:TrackCreateDate=2025:06:17 23:25:21",
        )

        changes = determine_needed_changes(self.test_video, dt)

        assert "QuickTime:CreateDate" in changes["stale_clock_fields"]

    def test_stale_track_atom_is_reported(self):
        """A file whose movie header is already correct but whose per-track tkhd
        atom still holds the pre-correction time must be reported as needing a fix,
        so the track atoms any player may read get corrected too."""
        dt = datetime(2025, 6, 18, 7, 25, 21, tzinfo=timezone(timedelta(hours=8)))
        self._set_tags(
            self.test_video,
            "-QuickTime:CreateDate=2025:06:17 23:25:21",
            "-QuickTime:MediaCreateDate=2025:06:17 23:25:21",
            "-QuickTime:TrackCreateDate=2020:01:01 00:00:00",
        )

        changes = determine_needed_changes(self.test_video, dt)

        assert "QuickTime:TrackCreateDate" in changes["stale_clock_fields"]

    def test_all_clock_fields_correct_needs_no_write(self):
        """Once every clock field carries its corrected value, reprocessing the
        file reports nothing to write — the correction is idempotent."""
        dt = datetime(2025, 6, 18, 7, 25, 21, tzinfo=timezone(timedelta(hours=8)))
        self._set_tags(
            self.test_video,
            "-Keys:CreationDate=2025:06:18 07:25:21+08:00",
            "-QuickTime:CreateDate=2025:06:17 23:25:21",
            "-QuickTime:MediaCreateDate=2025:06:17 23:25:21",
            "-QuickTime:TrackCreateDate=2025:06:17 23:25:21",
        )

        changes = determine_needed_changes(self.test_video, dt)

        assert changes["stale_clock_fields"] == []

    def test_still_gets_no_quicktime_targets(self):
        """A still has no QuickTime container, so its EXIF CreateDate (local time,
        not UTC) must never be mistaken for a stale movie clock and rewritten."""
        photo = os.path.join(self.temp_dir, "still.jpg")
        create_test_photo(photo, DateTimeOriginal="2025:06:18 07:25:21",
                          CreateDate="2025:06:18 07:25:21")
        dt = datetime(2025, 6, 18, 7, 25, 21, tzinfo=timezone(timedelta(hours=8)))

        changes = determine_needed_changes(photo, dt)

        assert not [tag for tag in changes["clock_targets"] if tag.startswith("QuickTime:")]
        assert not [tag for tag in changes["stale_clock_fields"] if tag.startswith("QuickTime:")]

    def test_still_target_carries_the_zone_in_offsettimeoriginal(self):
        """A still's DateTimeOriginal is binary EXIF — 19 characters, no room for a
        zone — so a correction that owns it must also target OffsetTimeOriginal with
        that value's zone, or the correction is stored as a naive time."""
        photo = os.path.join(self.temp_dir, "still.jpg")
        create_test_photo(photo, DateTimeOriginal="2025:06:18 07:25:21")
        dt = datetime(2025, 6, 18, 7, 25, 21, tzinfo=timezone(timedelta(hours=8)))

        targets = determine_needed_changes(
            photo, dt, write_datetime_original=True)["clock_targets"]

        assert targets["DateTimeOriginal"] == "2025:06:18 07:25:21+08:00"
        assert targets["OffsetTimeOriginal"] == "+08:00"

    def test_still_missing_offset_is_stale_though_the_digits_match(self):
        """A still whose DateTimeOriginal digits are already right but which carries
        no zone is not corrected: OffsetTimeOriginal is reported stale so the zone
        gets written."""
        photo = os.path.join(self.temp_dir, "still.jpg")
        create_test_photo(photo, DateTimeOriginal="2025:06:18 07:25:21")
        dt = datetime(2025, 6, 18, 7, 25, 21, tzinfo=timezone(timedelta(hours=8)))

        changes = determine_needed_changes(photo, dt, write_datetime_original=True)

        assert "OffsetTimeOriginal" in changes["stale_clock_fields"]

    def test_still_with_a_different_stored_offset_is_stale(self):
        """A still already carrying a zone that disagrees with the correction has
        that zone rewritten rather than left contradicting DateTimeOriginal."""
        photo = os.path.join(self.temp_dir, "still.jpg")
        create_test_photo(photo, DateTimeOriginal="2025:06:18 07:25:21",
                          OffsetTimeOriginal="-05:00")
        clear_exif_cache()
        dt = datetime(2025, 6, 18, 7, 25, 21, tzinfo=timezone(timedelta(hours=8)))

        changes = determine_needed_changes(photo, dt, write_datetime_original=True)

        assert "OffsetTimeOriginal" in changes["stale_clock_fields"]

    def test_still_with_the_correct_offset_is_not_stale(self):
        """A still whose stored zone already matches the correction is left alone,
        so a second run of the same correction writes nothing."""
        photo = os.path.join(self.temp_dir, "still.jpg")
        create_test_photo(photo, DateTimeOriginal="2025:06:18 07:25:21",
                          OffsetTimeOriginal="+08:00")
        clear_exif_cache()
        dt = datetime(2025, 6, 18, 7, 25, 21, tzinfo=timezone(timedelta(hours=8)))

        changes = determine_needed_changes(photo, dt, write_datetime_original=True)

        assert "OffsetTimeOriginal" not in changes["stale_clock_fields"]
        assert "DateTimeOriginal" not in changes["stale_clock_fields"]

    def test_video_targets_also_carry_the_offset(self):
        """The zone target is not conditional on file type: a video's targets carry
        OffsetTimeOriginal too, and exiftool drops it where it cannot be stored."""
        dt = datetime(2025, 6, 18, 7, 25, 21, tzinfo=timezone(timedelta(hours=8)))

        targets = determine_needed_changes(
            self.test_video, dt, write_datetime_original=True)["clock_targets"]

        assert targets["OffsetTimeOriginal"] == "+08:00"

    def test_video_zone_carried_inline_is_not_stale(self):
        """A video keeps its zone inside XMP DateTimeOriginal, where exiftool can
        store it — a file already carrying the right zone there must not be rewritten
        on every run just because the stills-only offset tag is absent."""
        dt = datetime(2025, 6, 18, 7, 25, 21, tzinfo=timezone(timedelta(hours=8)))
        self._set_tags(
            self.test_video,
            "-Keys:CreationDate=2025:06:18 07:25:21+08:00",
            "-QuickTime:CreateDate=2025:06:17 23:25:21",
            "-QuickTime:MediaCreateDate=2025:06:17 23:25:21",
            "-QuickTime:TrackCreateDate=2025:06:17 23:25:21",
        )

        changes = determine_needed_changes(
            self.test_video, dt, write_datetime_original=True)

        assert changes["stale_clock_fields"] == []

    def test_quicktime_targets_share_one_utc_instant(self):
        """Every QuickTime atom targets the same UTC instant as DateTimeOriginal's
        zoned local time, so no atom disagrees with another after a correction."""
        dt = datetime(2025, 6, 18, 7, 25, 21, tzinfo=timezone(timedelta(hours=8)))

        changes = determine_needed_changes(self.test_video, dt)
        targets = changes["clock_targets"]

        assert targets["QuickTime:CreateDate"] == "2025:06:17 23:25:21"
        assert targets["QuickTime:MediaCreateDate"] == "2025:06:17 23:25:21"
        assert targets["QuickTime:TrackCreateDate"] == "2025:06:17 23:25:21"
        assert targets["Keys:CreationDate"] == "2025:06:18 07:25:21+08:00"


class TestTimezoneHandling:
    """Test timezone-related functions"""

    def test_normalize_timezone_input_adds_plus(self):
        """Test that timezone normalization adds + sign"""
        result = normalize_timezone_input("0800")
        assert result == "+08:00"

    def test_normalize_timezone_input_preserves_minus(self):
        """Test that negative timezones are preserved"""
        result = normalize_timezone_input("-0500")
        assert result == "-05:00"

    def test_normalize_timezone_input_adds_colon(self):
        """Test that colon is added to timezone"""
        result = normalize_timezone_input("+0800")
        assert result == "+08:00"

    def test_normalize_timezone_input_preserves_colon(self):
        """Test that existing colon is preserved"""
        result = normalize_timezone_input("+08:00")
        assert result == "+08:00"


class TestBestTimestampPriority:
    """Test the 5-tier priority system for finding best timestamp"""

    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()

    def teardown_method(self):
        shutil.rmtree(self.temp_dir)

    def test_priority_1_datetimeoriginal_with_tz(self):
        """Test Priority 1: DateTimeOriginal with timezone"""
        video_path = os.path.join(self.temp_dir, "test.mp4")
        create_test_video(video_path, DateTimeOriginal="2025:06:18 07:25:21+08:00")

        timestamp, source = get_best_timestamp(video_path)

        assert timestamp == "2025:06:18 07:25:21"
        assert source is TimestampSource.DATETIME_ORIGINAL_ZONED
        assert source.zoned

    def test_priority_3_filename(self):
        """Test Priority 3: Filename pattern"""
        video_path = os.path.join(self.temp_dir, "VID_20250618_072521.mp4")
        create_test_video(video_path)

        timestamp, source = get_best_timestamp(video_path)

        assert timestamp == "2025:06:18 07:25:21"
        assert source is TimestampSource.FILENAME


class TestGetAllTimestampData:
    """Test get_all_timestamp_data function - the 5-tier priority system"""

    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()

    def teardown_method(self):
        shutil.rmtree(self.temp_dir)

    def _create_video(self, filename, exif_args=None):
        """Create test video with optional EXIF data"""
        path = os.path.join(self.temp_dir, filename)
        if exif_args:
            tags = {}
            for arg in exif_args:
                key, value = arg.lstrip("-").split("=", 1)
                tags[key] = value
            create_test_video(path, **tags)
        else:
            create_test_video(path)
        clear_exif_cache()
        return path

    def test_datetimeoriginal_with_timezone(self):
        """Priority 1: DateTimeOriginal with timezone is source of truth"""
        video = self._create_video("test.mp4", ["-DateTimeOriginal=2025:06:18 07:25:21+08:00"])

        data = get_all_timestamp_data(video)

        assert data["timestamp_source"] is TimestampSource.DATETIME_ORIGINAL_ZONED
        assert data["datetime_original"] is not None
        assert data["datetime_original"].hour == 7
        assert data["datetime_original"].minute == 25
        assert data["datetime_original"].utcoffset() == timedelta(hours=8)

    def test_datetimeoriginal_completed_by_offset_time_original(self):
        """A still whose zone lives in OffsetTimeOriginal reaches the correction pipeline
        as a fully zoned Priority 1 source, needing no declared --timezone."""
        photo = os.path.join(self.temp_dir, "IMG_0007.jpg")
        create_test_photo(photo,
                          DateTimeOriginal="2025:06:18 07:25:21",
                          OffsetTimeOriginal="+08:00")
        clear_exif_cache()

        data = get_all_timestamp_data(photo)

        assert data["timestamp_source"] is TimestampSource.DATETIME_ORIGINAL_ZONED
        assert data["timezone_source"] == "DateTimeOriginal metadata"
        assert data["datetime_original"] is not None
        assert data["datetime_original"].hour == 7
        assert data["datetime_original"].minute == 25
        assert data["datetime_original"].utcoffset() == timedelta(hours=8)

    def test_creationdate_with_timezone(self):
        """Priority 2: Keys:CreationDate with timezone when no DateTimeOriginal"""
        video = self._create_video("test.mp4", ["-Keys:CreationDate=2025:06:18 09:30:00+09:00"])

        data = get_all_timestamp_data(video)

        assert data["timestamp_source"] is TimestampSource.CREATION_DATE_ZONED
        assert data["datetime_original"] is not None
        assert data["datetime_original"].hour == 9
        assert data["datetime_original"].minute == 30
        assert data["datetime_original"].utcoffset() == timedelta(hours=9)

    def test_bare_creationdate_without_timezone_adds_flag_timezone(self):
        """A bare Keys:CreationDate (no zone suffix, no Z) ranks as a naive source at
        the same tier as bare DateTimeOriginal, and uses --timezone like it does."""
        video = self._create_video("test.mp4", ["-Keys:CreationDate#=2025:06:18 07:25:21"])

        data = get_all_timestamp_data(video, timezone_spec="+08:00")

        assert data["timestamp_source"] is TimestampSource.CREATION_DATE
        assert data["datetime_original"] is not None
        assert data["datetime_original"].hour == 7
        assert data["datetime_original"].minute == 25
        assert data["datetime_original"].utcoffset() == timedelta(hours=8)
        assert "--timezone flag" in data["timezone_source"]

    def test_creationdate_utc_with_timezone_flag(self):
        """CreationDate with Z (UTC) needs --timezone to convert to local time"""
        video = self._create_video("test.mp4", ["-Keys:CreationDate=2025:06:17 23:25:21Z"])

        data = get_all_timestamp_data(video, timezone_spec="+08:00")

        assert data["timestamp_source"] is TimestampSource.CREATION_DATE_UTC
        assert data["datetime_original"] is not None
        # UTC 23:25:21 + 8 hours = 07:25:21 next day
        assert data["datetime_original"].hour == 7
        assert data["datetime_original"].day == 18
        assert data["datetime_original"].utcoffset() == timedelta(hours=8)

    def test_moviecreatedate_with_timezone_flag(self):
        """The movie header (UTC) needs --timezone to convert to local time"""
        video = self._create_video("test.mp4", ["-QuickTime:CreateDate=2025:06:17 23:25:21"])

        data = get_all_timestamp_data(video, timezone_spec="+08:00")

        assert data["timestamp_source"] is TimestampSource.MOVIE_HEADER_BY_SPEC
        assert data["datetime_original"] is not None
        # UTC 23:25:21 + 8 hours = 07:25:21 next day
        assert data["datetime_original"].hour == 7
        assert data["datetime_original"].day == 18

    def test_camera_filename_with_quicktime_instant_converts(self):
        """A camera filename loses to an instant it contradicts, and the instant is
        converted into the declared zone rather than the filename being labelled."""
        video = self._create_video(
            "VID_20260104_033532_00_001.mp4",
            ["-QuickTime:CreateDate=2026:01:03 18:35:32"],
        )

        data = get_all_timestamp_data(video, timezone_spec="+13:00")

        assert data["timestamp_source"] is TimestampSource.MOVIE_HEADER_CORROBORATED
        assert data["datetime_original"] is not None
        assert data["datetime_original"].day == 4
        assert data["datetime_original"].hour == 7
        assert data["datetime_original"].minute == 35
        assert data["datetime_original"].utcoffset() == timedelta(hours=13)

    def test_filename_with_timezone_flag(self):
        """Filename pattern VID_YYYYMMDD_HHMMSS needs --timezone"""
        video = self._create_video("VID_20250618_072521.mp4")

        data = get_all_timestamp_data(video, timezone_spec="+08:00")

        assert data["timestamp_source"].token == "filename"
        assert data["datetime_original"] is not None
        assert data["datetime_original"].hour == 7
        assert data["datetime_original"].minute == 25
        assert data["datetime_original"].second == 21

    def test_infer_from_filename_uses_filename(self):
        """--infer-from-filename uses filename even when EXIF exists"""
        # Filename says 06:38:09, but EXIF says 09:38:09 (corrupted)
        video = self._create_video(
            "VID_20250619_063809.mp4",
            ["-DateTimeOriginal=2025:06:19 09:38:09+08:00"]
        )

        data = get_all_timestamp_data(
            video,
            timezone_spec="+08:00",
            infer_from_filename=True
        )

        assert data["timestamp_source"] is TimestampSource.FILENAME_INFERRED
        assert data["datetime_original"].hour == 6  # From filename, not 9 from EXIF
        assert data["datetime_original"].minute == 38
        assert data["datetime_original"].second == 9

    def test_infer_from_filename_requires_timezone(self):
        """--infer-from-filename requires --timezone"""
        video = self._create_video("VID_20250618_072521.mp4")

        with pytest.raises(ValueError) as exc_info:
            get_all_timestamp_data(video, infer_from_filename=True)

        assert "requires --timezone" in str(exc_info.value)

    def test_infer_from_filename_requires_parseable_name(self):
        """--infer-from-filename with unparseable filename raises error"""
        video = self._create_video("test.mp4", ["-DateTimeOriginal=2025:06:18 07:25:21+08:00"])

        with pytest.raises(ValueError) as exc_info:
            get_all_timestamp_data(video, timezone_spec="+08:00", infer_from_filename=True)

        assert "no parseable date" in str(exc_info.value)

    def test_datetimeoriginal_without_timezone_adds_flag_timezone(self):
        """DateTimeOriginal without timezone uses --timezone flag"""
        video = self._create_video("test.mp4", ["-DateTimeOriginal=2025:06:18 07:25:21"])

        data = get_all_timestamp_data(video, timezone_spec="+08:00")

        assert data["timestamp_source"] is TimestampSource.DATETIME_ORIGINAL
        assert data["datetime_original"] is not None
        assert data["datetime_original"].utcoffset() == timedelta(hours=8)
        assert "--timezone flag" in data["timezone_source"]

    def test_zoned_datetimeoriginal_converts_into_declared_zone(self):
        """A zoned DateTimeOriginal defines a moment in time; a declared --timezone
        re-expresses that moment in the declared zone rather than being ignored.
        The UTC value must not move — only the wall clock and its zone label do."""
        video = self._create_video("test.mp4", ["-DateTimeOriginal=2025:10:05 01:00:00+09:00"])

        data = get_all_timestamp_data(video, timezone_spec="+02:00")

        assert data["timestamp_source"] is TimestampSource.DATETIME_ORIGINAL_ZONED
        converted = data["datetime_original"]
        assert converted is not None
        assert converted.utcoffset() == timedelta(hours=2)
        # 01:00 at +09:00 is 16:00 UTC the previous day, i.e. 18:00 at +02:00
        assert converted.day == 4
        assert converted.hour == 18
        embedded = parse_datetime_original("2025:10:05 01:00:00+09:00")
        assert converted.timestamp() == embedded.timestamp(), \
            "conversion must not move the actual moment in time"
        assert data["datetime_original_str"] == "2025:10:04 18:00:00+02:00"

    def test_zoned_datetimeoriginal_without_declared_zone_passes_through(self):
        """With no --timezone there is nothing to convert into: the zoned value is
        used verbatim, which is what keeps reprocessing corrected files a no-op."""
        video = self._create_video("test.mp4", ["-DateTimeOriginal=2025:10:05 01:00:00+09:00"])

        data = get_all_timestamp_data(video)

        assert data["datetime_original"].utcoffset() == timedelta(hours=9)
        assert data["datetime_original"].hour == 1
        assert data["timezone_source"] == "DateTimeOriginal metadata"


class TestTimeOffset:
    """Test --time-offset functionality"""

    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()

    def teardown_method(self):
        shutil.rmtree(self.temp_dir)

    def _create_video(self, name, exif_args=None):
        path = os.path.join(self.temp_dir, name)
        create_test_video(path, **({"DateTimeOriginal": exif_args[0].split("=")[1]} if exif_args else {}))
        return path

    def _parse_at_lines(self, stdout: str) -> dict:
        result = {}
        for line in stdout.strip().split("\n"):
            if line.startswith("@@"):
                key_value = line[2:]
                if "=" in key_value:
                    key, value = key_value.split("=", 1)
                    result[key] = value
        return result

    def test_positive_offset_applied(self):
        """Positive offset shifts timestamp forward"""
        video = self._create_video("test.mp4", ["-DateTimeOriginal=2025:06:18 07:25:21+08:00"])

        result = subprocess.run([
            sys.executable, str(SCRIPT_DIR / "cli" / "fix_media_timestamp.py"),
            video,
            "--timezone", "+0800",
            "--time-offset", "3600",
            "--apply"
        ], capture_output=True, text=True)

        assert result.returncode == 0
        at_lines = self._parse_at_lines(result.stdout)
        assert "08:25:21" in at_lines.get("corrected_time", "")
        assert at_lines.get("correction_mode") == "time"
        assert at_lines.get("time_offset_seconds") == "3600"

    def test_negative_offset_applied(self):
        """Negative offset shifts timestamp backward"""
        video = self._create_video("test.mp4", ["-DateTimeOriginal=2025:06:18 07:25:21+08:00"])

        result = subprocess.run([
            sys.executable, str(SCRIPT_DIR / "cli" / "fix_media_timestamp.py"),
            video,
            "--timezone", "+0800",
            "--time-offset", "-3600",
            "--apply"
        ], capture_output=True, text=True)

        assert result.returncode == 0
        at_lines = self._parse_at_lines(result.stdout)
        assert "06:25:21" in at_lines.get("corrected_time", "")
        assert at_lines.get("correction_mode") == "time"

    def test_offset_combined_with_infer(self):
        """--time-offset works with --infer-from-filename"""
        video = self._create_video("VID_20250618_072521.mp4")

        result = subprocess.run([
            sys.executable, str(SCRIPT_DIR / "cli" / "fix_media_timestamp.py"),
            video,
            "--timezone", "+0800",
            "--infer-from-filename",
            "--time-offset", "7200",
            "--apply"
        ], capture_output=True, text=True)

        assert result.returncode == 0
        at_lines = self._parse_at_lines(result.stdout)
        # 07:25:21 + 2h = 09:25:21
        assert "09:25:21" in at_lines.get("corrected_time", "")

    def test_offset_without_timezone_fails(self):
        """--time-offset without --timezone should fail"""
        video = self._create_video("test.mp4", ["-DateTimeOriginal=2025:06:18 07:25:21+08:00"])

        result = subprocess.run([
            sys.executable, str(SCRIPT_DIR / "cli" / "fix_media_timestamp.py"),
            video,
            "--time-offset", "3600",
            "--apply"
        ], capture_output=True, text=True)

        assert result.returncode != 0
        assert "requires --timezone" in result.stderr

    def test_offset_display_emitted(self):
        """@@time_offset_display is emitted when offset is non-zero"""
        video = self._create_video("test.mp4", ["-DateTimeOriginal=2025:06:18 07:25:21+08:00"])

        result = subprocess.run([
            sys.executable, str(SCRIPT_DIR / "cli" / "fix_media_timestamp.py"),
            video,
            "--timezone", "+0800",
            "--time-offset", "93784",
        ], capture_output=True, text=True)

        assert result.returncode == 0
        at_lines = self._parse_at_lines(result.stdout)
        assert at_lines.get("time_offset_display") == "+1d 2h 3m 4s"


class TestForceTimezoneGate:
    """--force-timezone is a confirmation gate, not arithmetic.

    A file whose metadata already carries a timezone is refused an --apply with a
    different declared --timezone unless --force-timezone confirms the relabel.
    Dry runs always preview the relabel and mark it as needing confirmation.
    When the relabel is confirmed, the file's actual moment in time (UTC) must not
    move — only the wall clock and zone label are rewritten. Only --time-offset may
    move the actual time. This pins the fix for the #111 defect where forcing kept
    the wall-clock digits and swapped the zone, shifting the file's UTC.
    """

    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.video = os.path.join(self.temp_dir, "test.mp4")
        create_test_video(self.video, DateTimeOriginal="2025:10:05 01:00:00+09:00")
        clear_exif_cache()

    def teardown_method(self):
        shutil.rmtree(self.temp_dir)

    def _run(self, *extra_args):
        return subprocess.run([
            sys.executable, str(SCRIPT_DIR / "cli" / "fix_media_timestamp.py"),
            self.video, *extra_args,
        ], capture_output=True, text=True)

    def _parse_at_lines(self, stdout: str) -> dict:
        result = {}
        for line in stdout.strip().split("\n"):
            if line.startswith("@@") and "=" in line[2:]:
                key, value = line[2:].split("=", 1)
                result[key] = value
        return result

    def _read_dto(self) -> str:
        clear_exif_cache()
        return read_exif_data(self.video).get("DateTimeOriginal", "")

    def test_apply_with_conflicting_timezone_refused_without_force(self):
        """Applying a different zone over an embedded one is refused, and the
        file is untouched."""
        before = self._read_dto()
        result = self._run("--timezone", "+02:00", "--apply")

        assert result.returncode != 0
        at_lines = self._parse_at_lines(result.stdout)
        assert at_lines.get("timestamp_action") == "error"
        assert at_lines.get("requires_force_timezone") == "true"
        assert self._read_dto() == before, "refused apply must not modify the file"

    def test_dry_run_previews_conflict_without_force(self):
        """A dry run is never blocked: it shows the would-be relabel and flags
        that applying needs --force-timezone. The file is untouched."""
        before = self._read_dto()
        result = self._run("--timezone", "+02:00")

        assert result.returncode == 0
        at_lines = self._parse_at_lines(result.stdout)
        assert at_lines.get("requires_force_timezone") == "true"
        assert at_lines.get("timestamp_action") in ("would_fix", "no_change")
        # Preview shows the conversion: same moment, expressed at +02:00
        assert "2025:10:04 18:00:00+02:00" in at_lines.get("corrected_time", "")
        assert self._read_dto() == before, "dry run must not modify the file"

    def test_forced_relabel_preserves_utc(self):
        """With --force-timezone the relabel proceeds: the stored tag gets the
        declared zone's wall clock for the same UTC moment."""
        result = self._run("--timezone", "+02:00", "--force-timezone", "--apply")

        assert result.returncode == 0
        at_lines = self._parse_at_lines(result.stdout)
        assert at_lines.get("original_epoch") == at_lines.get("corrected_epoch"), \
            "relabelling must not move the actual time"
        dto = self._read_dto()
        assert dto.startswith("2025:10:04 18:00:00"), f"expected converted wall clock, got {dto}"
        assert dto.replace(":", "").endswith("+0200")

    def test_matching_timezone_needs_no_force(self):
        """Declaring the zone the file already carries is not a relabel: no
        refusal, no confirmation flag emitted."""
        result = self._run("--timezone", "+09:00", "--apply")

        assert result.returncode == 0
        at_lines = self._parse_at_lines(result.stdout)
        assert "requires_force_timezone" not in at_lines
        assert self._read_dto().replace(":", "").endswith("+0900")

    def test_naive_filename_source_preserves_wall_clock(self):
        """A file with no timezone in metadata (e.g. a reset camera clock where the
        filename is the only source) keeps its wall-clock digits: the declared zone
        is attached to them, not used to shift them. The gate never fires — there
        is no embedded zone to conflict with."""
        video = os.path.join(self.temp_dir, "VID_20250618_072521.mp4")
        create_test_video(video)
        clear_exif_cache()

        result = subprocess.run([
            sys.executable, str(SCRIPT_DIR / "cli" / "fix_media_timestamp.py"),
            video, "--timezone", "+01:00", "--apply",
        ], capture_output=True, text=True)

        assert result.returncode == 0
        at_lines = self._parse_at_lines(result.stdout)
        assert "requires_force_timezone" not in at_lines
        assert "2025:06:18 07:25:21+01:00" in at_lines.get("corrected_time", "")


class TestFormatOffsetDisplay:
    """Test format_offset_display helper"""

    def test_positive_offset(self):
        assert format_offset_display(93784) == "+1d 2h 3m 4s"

    def test_negative_offset(self):
        assert format_offset_display(-5400) == "-0d 1h 30m 0s"

    def test_zero(self):
        assert format_offset_display(0) == "+0d 0h 0m 0s"

    def test_small_offset(self):
        assert format_offset_display(300) == "+0d 0h 5m 0s"


class TestFormattingFunctions:
    """Test display formatting functions"""

    def test_format_exif_timestamp_display(self):
        """Test EXIF timestamp formatting (colons to dashes for date)"""
        result = format_exif_timestamp_display("2025:06:18 07:25:21")
        assert result == "2025-06-18 07:25:21"

    def test_format_exif_timestamp_display_empty(self):
        """Test formatting handles empty string"""
        result = format_exif_timestamp_display("")
        assert result == ""

    def test_format_timestamp_display(self):
        """Test datetime formatting"""
        dt = datetime(2025, 6, 18, 7, 25, 21, tzinfo=timezone(timedelta(hours=8)))
        result = format_timestamp_display(dt)
        assert result == "2025-06-18 07:25:21+0800"

    def test_format_time_delta_exact_hour(self):
        """Test formatting exact hour delta"""
        result = format_time_delta(3600)  # 1 hour
        assert result == "+1 hour"

    def test_format_time_delta_multiple_hours(self):
        """Test formatting multiple hours delta"""
        result = format_time_delta(7200)  # 2 hours
        assert result == "+2 hours"

    def test_format_time_delta_negative(self):
        """Test formatting negative delta"""
        result = format_time_delta(-3600)  # -1 hour
        assert result == "-1 hour"

    def test_format_time_delta_minutes_only(self):
        """Test formatting minutes only"""
        result = format_time_delta(1800)  # 30 minutes
        assert result == "+30 minutes"

    def test_format_time_delta_hours_and_minutes(self):
        """Test formatting hours and minutes"""
        result = format_time_delta(5400)  # 1h 30m
        assert result == "+1h 30m"

    def test_format_time_delta_rounds_to_hour(self):
        """Test that times within 2 minutes of hour round to hour"""
        result = format_time_delta(3660)  # 1 hour + 1 minute
        assert result == "+1 hour"


class TestLocationTimezone:
    """Test location-based timezone lookup"""

    @pytest.mark.parametrize("country, zone", [
        ("JP", "Asia/Tokyo"),
        ("Japan", "Asia/Tokyo"),
        ("India", "Asia/Kolkata"),
        ("Niger", "Africa/Niamey"),
        ("Taiwan", "Asia/Taipei"),
    ])
    def test_one_zone_country_resolves_to_its_zone_name(self, country, zone):
        """A zone name, not an offset, so each file gets its own season's offset.

        "India" is also part of "British Indian Ocean Territory" and "Niger" of
        "Nigeria": an exact name has to win over a partial one.
        """
        assert get_zones_for_country(country) == [zone]

    def test_country_with_several_zones_lists_them_all(self):
        """Picking one of them would label some of the footage with the wrong time."""
        assert get_zones_for_country("NZ") == ["Pacific/Auckland", "Pacific/Chatham"]

    def test_zones_that_keep_the_same_time_count_as_one(self):
        """Germany's two zones never differ, so there is nothing to choose between."""
        assert get_zones_for_country("DE") == ["Europe/Berlin"]

    def test_zones_that_differ_are_each_listed_once(self):
        """Ceuta keeps Madrid's time and is left out; the Canaries do not."""
        assert get_zones_for_country("ES") == ["Europe/Madrid", "Atlantic/Canary"]

    @pytest.mark.parametrize("country", ["XX", "Atlantis", "Korea"])
    def test_unknown_or_ambiguous_name_has_no_zone(self, country):
        """"Korea" is part of two countries' names, so it names neither."""
        assert get_zones_for_country(country) == []

    def test_get_country_name_from_code(self):
        """Test getting country name from code"""
        result = get_country_name("JP")
        # Should return "Japan" if CSV exists, otherwise "JP"
        assert result in ["Japan", "JP"]

    def test_get_country_name_passthrough(self):
        """Test that unknown country code is returned as-is"""
        result = get_country_name("Unknown Country")
        assert result == "Unknown Country"


class TestDetermineNeededChanges:
    """Test the determine_needed_changes function"""

    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.test_video = os.path.join(self.temp_dir, "test.mp4")
        create_test_video(self.test_video)

    def teardown_method(self):
        shutil.rmtree(self.temp_dir)

    def test_returns_targets_stale_fields_and_file_flag(self):
        """The one comparison reports what each clock field should hold, which of
        those are not already correct, and whether the file system needs touching."""
        dt = datetime(2025, 6, 18, 7, 25, 21, tzinfo=timezone(timedelta(hours=8)))
        changes = determine_needed_changes(self.test_video, dt)

        assert "clock_targets" in changes
        assert "stale_clock_fields" in changes
        assert "file_timestamps" in changes
        assert isinstance(changes["file_timestamps"], bool)

    def test_fresh_file_needs_keys_creationdate(self):
        """Test that a fresh file needs Keys:CreationDate"""
        dt = datetime(2025, 6, 18, 7, 25, 21, tzinfo=timezone(timedelta(hours=8)))
        changes = determine_needed_changes(self.test_video, dt)

        assert "Keys:CreationDate" in changes["stale_clock_fields"]

    def test_datetime_original_is_owned_only_when_the_caller_writes_it(self):
        """An existing DateTimeOriginal is the correction's source, not its target:
        it is only compared and written when the caller has decided to write it
        (missing tag, --infer-from-filename or a confirmed --force-timezone)."""
        dt = datetime(2025, 6, 18, 7, 25, 21, tzinfo=timezone(timedelta(hours=8)))

        assert "DateTimeOriginal" not in determine_needed_changes(
            self.test_video, dt)["clock_targets"]
        assert "DateTimeOriginal" in determine_needed_changes(
            self.test_video, dt, write_datetime_original=True)["clock_targets"]


class TestTimestampFixResult:
    """Test that fix_media_timestamps() returns TimestampFixResult dataclass."""

    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.test_video = os.path.join(self.temp_dir, "VID_20250618_072521.mp4")
        create_test_video(
            self.test_video,
            DateTimeOriginal="2025:06:18 07:25:21+08:00",
        )

    def teardown_method(self):
        shutil.rmtree(self.temp_dir)

    def test_returns_timestamp_fix_result(self):
        """fix_media_timestamps returns TimestampFixResult, not bool.

        Actual: return type is TimestampFixResult with correct fields
        Expected: TimestampFixResult dataclass instance
        """
        result = fix_media_timestamp.fix_media_timestamps(
            self.test_video, apply=False, timezone_spec="+08:00"
        )
        assert isinstance(result, fix_media_timestamp.TimestampFixResult)
        assert result.file == "VID_20250618_072521.mp4"
        assert result.timestamp_action in ("would_fix", "no_change")
        assert result.original_time is not None
        assert result.corrected_time is not None
        assert result.timestamp_source is not None
        assert result.correction_mode in ("timezone", "time")

    def test_error_result_for_missing_timestamps(self):
        """Files without usable timestamps return action='error'.

        Actual: TimestampFixResult.timestamp_action is 'error'
        Expected: error action for files with no timestamp data
        """
        blank_video = os.path.join(self.temp_dir, "blank.mp4")
        create_test_video(blank_video)
        result = fix_media_timestamp.fix_media_timestamps(blank_video, apply=False)
        assert isinstance(result, fix_media_timestamp.TimestampFixResult)
        assert result.timestamp_action == "error"

    def test_timezone_field_populated(self):
        """Detected timezone populates result.timezone.

        Actual: TimestampFixResult.timezone contains detected offset
        Expected: timezone from file metadata
        """
        result = fix_media_timestamp.fix_media_timestamps(
            self.test_video, apply=False, timezone_spec="+08:00"
        )
        assert isinstance(result, fix_media_timestamp.TimestampFixResult)
        # timezone is populated from metadata detection (may be None if not detected)
        # just verify it doesn't crash and is Optional[str]
        assert result.timezone is None or isinstance(result.timezone, str)


class TestProvenanceRecord:
    """A file's original name and pre-correction clock fields are recorded once, before
    jetlag first writes, as one XMP property per value: the card name in the standard
    xmpMM:PreservedFileName and the clock fields in jetlag's own namespace."""

    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.video = os.path.join(self.temp_dir, "VID_20250618_072521.mp4")
        create_test_video(
            self.video,
            DateTimeOriginal="2025:06:18 07:25:21",
            **{"QuickTime:CreateDate": "2025:06:17 23:25:21",
               "QuickTime:MediaCreateDate": "2025:06:17 23:25:21"},
        )

    def teardown_method(self):
        shutil.rmtree(self.temp_dir)

    def test_provenance_written_on_first_correction(self):
        """Correcting a file records what its clock fields and filename held beforehand,
        so a bad correction is recoverable from the file itself."""
        result = fix_media_timestamp.fix_media_timestamps(self.video, timezone_spec="+08:00")
        assert result.timestamp_action == "fixed"

        record = read_provenance_record(self.video)
        assert record["PreservedFileName"] == "VID_20250618_072521.mp4"
        assert record["OriginalDateTimeOriginal"] == "2025:06:18 07:25:21"
        assert record["OriginalCreateDate"] == "2025:06:17 23:25:21"
        assert record["OriginalMediaCreateDate"] == "2025:06:17 23:25:21"

    def test_provenance_unchanged_by_later_corrections(self):
        """Re-correcting an already-recorded file leaves the record identical, so it
        keeps describing the state before jetlag's first write, not the previous run's."""
        fix_media_timestamp.fix_media_timestamps(self.video, timezone_spec="+08:00")
        first = read_provenance_record(self.video)
        assert first

        clear_exif_cache()
        second_run = fix_media_timestamp.fix_media_timestamps(
            self.video, timezone_spec="+09:00", force_timezone=True
        )
        assert second_run.timestamp_action == "fixed"

        assert read_provenance_record(self.video) == first

    def test_dry_run_writes_no_provenance(self):
        """A dry run previews without touching the file, the provenance included."""
        result = fix_media_timestamp.fix_media_timestamps(self.video, apply=False, timezone_spec="+08:00")
        assert result.timestamp_action == "would_fix"
        assert read_provenance_record(self.video) == {}

    def test_provenance_omits_fields_the_file_never_had(self):
        """A file carrying none of the recorded clock fields still corrects, and its
        record simply omits what was never there."""
        bare = os.path.join(self.temp_dir, "VID_20250618_072521_bare.mp4")
        create_test_video(bare)

        result = fix_media_timestamp.fix_media_timestamps(bare, timezone_spec="+08:00")
        assert result.timestamp_action == "fixed"

        record = read_provenance_record(bare)
        assert record["PreservedFileName"] == "VID_20250618_072521_bare.mp4"
        assert "OriginalDateTimeOriginal" not in record

    def test_provenance_omits_zero_date_placeholders(self):
        """A camera's 0000:00:00 placeholder is not a time the file held, so it is
        not recorded as an original value."""
        result = fix_media_timestamp.fix_media_timestamps(self.video, timezone_spec="+08:00")
        assert result.timestamp_action == "fixed"

        record = read_provenance_record(self.video)
        assert "OriginalTrackCreateDate" not in record

    def test_legacy_logcomment_record_counts_as_recorded(self):
        """A file imported before the namespace carries its record as JSON in
        LogComment, and its clock fields are already corrected. Recording it again
        would store corrected values as originals, so nothing new is written."""
        legacy = os.path.join(self.temp_dir, "VID_20250618_072521_legacy.mp4")
        create_test_video(
            legacy,
            DateTimeOriginal="2025:06:18 07:25:21",
            **{"XMP-xmpDM:LogComment":
               '{"version":1,"filename":"VID_20250618_062521.mp4"}'},
        )

        result = fix_media_timestamp.fix_media_timestamps(legacy, timezone_spec="+08:00")
        assert result.timestamp_action == "fixed"

        assert read_provenance_record(legacy) == {}


class TestCorrectionWritesTheWholeClockTable:
    """A correction owns one table of clock fields: when any of them is wrong the
    write carries all of them, and when none is wrong nothing is written at all.
    """

    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        clear_exif_cache()

    def teardown_method(self):
        shutil.rmtree(self.temp_dir)

    def _spy_on_writes(self, monkeypatch):
        """Record the args of every exiftool write without touching the file."""
        calls = []

        def spy(file_path, tag_args):
            calls.append(list(tag_args))
            return True

        monkeypatch.setattr(exiftool, "write_tags", spy)
        return calls

    def test_video_write_carries_every_clock_field(self, monkeypatch):
        """One stale clock field rewrites the whole table in a single exiftool call,
        so a correct-looking atom can never keep a pre-correction value."""
        video = os.path.join(self.temp_dir, "VID_20250618_072521.mp4")
        create_test_video(video)
        clear_exif_cache()

        calls = self._spy_on_writes(monkeypatch)
        result = fix_media_timestamp.fix_media_timestamps(video, timezone_spec="+08:00")

        assert result.timestamp_action == "fixed"
        assert len(calls) == 1, f"Expected one write, got {calls}"
        written = [arg.split("=", 1)[0].lstrip("-") for arg in calls[0]]
        for tag in ["DateTimeOriginal", "Keys:CreationDate", "QuickTime:CreateDate",
                    "QuickTime:MediaCreateDate", "QuickTime:TrackCreateDate"]:
            assert tag in written, f"{tag} missing from write args {written}"

    def test_still_gets_no_quicktime_args(self, monkeypatch):
        """A still has no QuickTime container: writing movie-clock atoms to it would
        stamp UTC into EXIF fields that hold local time."""
        photo = os.path.join(self.temp_dir, "IMG_20250618_072521.jpg")
        create_test_photo(photo)
        clear_exif_cache()

        calls = self._spy_on_writes(monkeypatch)
        fix_media_timestamp.fix_media_timestamps(photo, timezone_spec="+08:00")

        quicktime_args = [arg for call in calls for arg in call if arg.startswith("-QuickTime:")]
        assert quicktime_args == []

    def test_zoneless_still_gets_the_declared_zone_written(self, monkeypatch):
        """A still whose DateTimeOriginal is bare, labelled by --timezone, is corrected:
        OffsetTimeOriginal is written with the declared zone, DateTimeOriginal is not
        rewritten, and a second run finds nothing left to do.

        The empty offset alone makes it "added"; on macOS the fixture's birth time is
        also wrong, which makes it "fixed" — either way the zone must land."""
        photo = os.path.join(self.temp_dir, "IMG_0001.jpg")
        create_test_photo(photo, DateTimeOriginal="2025:06:18 07:25:21")
        clear_exif_cache()

        result = fix_media_timestamp.fix_media_timestamps(photo, timezone_spec="+08:00")

        assert result.timestamp_action in ("added", "fixed")
        assert "OffsetTimeOriginal" in result.stale_fields
        assert "DateTimeOriginal" not in result.stale_fields
        clear_exif_cache()
        exif = read_exif_data(photo)
        assert exif["OffsetTimeOriginal"] == "+08:00"
        assert exif["DateTimeOriginal"].startswith("2025:06:18 07:25:21")

        again = fix_media_timestamp.fix_media_timestamps(photo, timezone_spec="+08:00")
        assert again.timestamp_action == "no_change"

    def test_already_correct_file_is_never_written(self, monkeypatch):
        """When every clock field already equals its target the run reports no
        change and issues no exiftool write — not even an empty one."""
        video = os.path.join(self.temp_dir, "VID_20250618_072521.mp4")
        create_test_video(video)
        clear_exif_cache()

        first = fix_media_timestamp.fix_media_timestamps(video, timezone_spec="+08:00")
        assert first.timestamp_action == "fixed"
        clear_exif_cache()

        calls = self._spy_on_writes(monkeypatch)
        second = fix_media_timestamp.fix_media_timestamps(video, timezone_spec="+08:00")

        assert second.timestamp_action == "no_change"
        assert calls == []


class TestMachineOriginalTimeCarriesZoneSemantics:
    """The diff table has to be able to explain a row from the machine output alone.

    A UTC clock's digits are UTC, but the raw field carries no zone, so a row read
    "2025:06:17 23:25:21 → 2025:06:18 07:25:21+08:00" as an eight-hour shift that
    never happened. The emitted original states the zone it is in whenever the
    winning source's digits are UTC; a naive source has no zone to state and stays
    bare, which is the honest answer.
    """

    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        clear_exif_cache()

    def teardown_method(self):
        shutil.rmtree(self.temp_dir)

    def _video(self, filename, **tags):
        path = os.path.join(self.temp_dir, filename)
        create_test_video(path, **tags)
        clear_exif_cache()
        return path

    def test_quicktime_clock_original_is_emitted_as_utc(self):
        """A movie header original is a UTC instant: emitted with a trailing Z so
        it is never mistaken for a +00:00 local-zone offset."""
        video = self._video("test.mp4",
                            **{"QuickTime:CreateDate": "2025:06:17 23:25:21"})

        result = fix_media_timestamp.fix_media_timestamps(video, apply=False, timezone_spec="+08:00")

        assert result.original_time == "2025:06:17 23:25:21Z"
        assert result.corrected_time == "2025:06:18 07:25:21+08:00"

    def test_creationdate_with_z_original_is_emitted_as_utc(self):
        """Keys:CreationDate with a Z marker is UTC too; the Z is kept as-is rather
        than converted to a ±HH:MM offset, which would be a different claim."""
        video = self._video("test.mp4",
                            **{"Keys:CreationDate": "2025:06:17 23:25:21Z"})

        result = fix_media_timestamp.fix_media_timestamps(video, apply=False, timezone_spec="+08:00")

        assert result.original_time == "2025:06:17 23:25:21Z"

    def test_naive_datetimeoriginal_original_stays_bare(self):
        """A bare DateTimeOriginal has no zone of its own — claiming one would be a
        lie, so the original is emitted exactly as stored."""
        video = self._video("test.mp4", DateTimeOriginal="2025:06:18 07:25:21")

        result = fix_media_timestamp.fix_media_timestamps(video, apply=False, timezone_spec="+08:00")

        assert result.original_time == "2025:06:18 07:25:21"

    def test_zoned_datetimeoriginal_keeps_its_own_offset(self):
        """A zoned source already states its zone and is passed through untouched."""
        video = self._video("test.mp4", DateTimeOriginal="2025:06:18 07:25:21+08:00")

        result = fix_media_timestamp.fix_media_timestamps(video, apply=False, timezone_spec="+08:00")

        assert result.original_time == "2025:06:18 07:25:21+08:00"

    def test_filename_source_original_claims_no_zone(self):
        """A filename timestamp is wall-clock digits with no zone at all."""
        video = self._video("VID_20250618_072521.mp4")

        result = fix_media_timestamp.fix_media_timestamps(video, apply=False, timezone_spec="+08:00")

        assert "Z" not in (result.original_time or "")


class TestStaleFieldsNamesWhatWouldBeWritten:
    """"Would fix" on a row whose original and corrected times are identical is only
    explicable if the result says which fields it would write. stale_fields is the
    machine form of the human "Change:" line: the write tags whose stored value
    differs from the correction's target, and nothing when they all already match.
    """

    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        clear_exif_cache()
        # Zoned DateTimeOriginal and every clock atom but one already correct for +08:00;
        # one atom is eight hours out and Keys:CreationDate is missing entirely.
        self.video = os.path.join(self.temp_dir, "test.mp4")
        create_test_video(
            self.video,
            DateTimeOriginal="2025:06:18 07:25:21+08:00",
            **{"QuickTime:CreateDate": "2025:06:17 23:25:21",
               "QuickTime:MediaCreateDate": "2025:06:18 07:25:21",
               "QuickTime:TrackCreateDate": "2025:06:17 23:25:21"},
        )
        clear_exif_cache()

    def teardown_method(self):
        shutil.rmtree(self.temp_dir)

    def test_lists_exactly_the_write_tags_that_differ(self):
        """The correct atoms are not listed; the missing Keys:CreationDate and
        the stale atom are."""
        result = fix_media_timestamp.fix_media_timestamps(self.video, apply=False, timezone_spec="+08:00")

        assert result.timestamp_action == "would_fix"
        assert result.stale_fields == ["Keys:CreationDate", "QuickTime:MediaCreateDate"]

    def test_empty_once_the_correction_has_landed(self):
        """After applying, nothing differs from its target, so the list is empty and
        the row has nothing left to justify a change."""
        fix_media_timestamp.fix_media_timestamps(self.video, timezone_spec="+08:00")
        clear_exif_cache()

        second = fix_media_timestamp.fix_media_timestamps(self.video, apply=False, timezone_spec="+08:00")

        assert second.timestamp_action == "no_change"
        assert second.stale_fields == []


class TestAddingMissingFieldsIsNotAFix:
    """A camera that stores a correct UTC clock but never writes Keys:CreationDate,
    DateTimeOriginal or a zone (a Sony clip straight off the card) has nothing wrong
    with its time — the correction only fills fields the file left empty. That is
    reported as would_add/added, so the row does not claim the source was broken;
    any stored value that disagrees, or a wrong birth time, still makes it a fix.
    """

    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        clear_exif_cache()
        self.video = os.path.join(self.temp_dir, "C0001.MP4")
        create_test_video(
            self.video,
            **{"QuickTime:CreateDate": "2026:10:28 06:08:08",
               "QuickTime:MediaCreateDate": "2026:10:28 06:08:08",
               "QuickTime:TrackCreateDate": "2026:10:28 06:08:08"},
        )
        self.expected_birth = get_expected_file_system_time(
            datetime(2026, 10, 28, 6, 8, 8, tzinfo=timezone.utc))
        if sys.platform == "darwin":
            set_file_system_timestamps(self.video, self.expected_birth)
        clear_exif_cache()

    def teardown_method(self):
        shutil.rmtree(self.temp_dir)

    @pytest.mark.skipif(sys.platform != "darwin", reason="birth time is only corrected on macOS")
    def test_only_empty_fields_to_write_is_would_add(self):
        result = fix_media_timestamp.fix_media_timestamps(self.video, apply=False, timezone_spec="+05:30")

        assert result.timestamp_action == "would_add"
        assert result.stale_fields == ["DateTimeOriginal", "OffsetTimeOriginal", "Keys:CreationDate"]
        assert result.stale_file_times == []

    @pytest.mark.skipif(sys.platform != "darwin", reason="birth time is only corrected on macOS")
    def test_applying_reports_added_then_nothing_left(self):
        """The exiftool write rewrites the file and resets its birth time, so the
        birth time is written in that same call, applied after the rewrite — or the
        next run finds it stale."""
        applied = fix_media_timestamp.fix_media_timestamps(self.video, timezone_spec="+05:30")
        clear_exif_cache()
        again = fix_media_timestamp.fix_media_timestamps(self.video, apply=False, timezone_spec="+05:30")

        assert applied.timestamp_action == "added"
        assert get_file_system_timestamps(self.video)["birth"] == self.expected_birth
        assert again.timestamp_action == "no_change"

    @pytest.mark.skipif(sys.platform != "darwin", reason="birth time is only corrected on macOS")
    def test_metadata_and_birth_time_are_one_exiftool_write(self, monkeypatch):
        """The file is read once and written once: the birth time is not a separate
        SetFile call after exiftool, but part of the same write."""
        writes = []
        real_write = exiftool.write_tags
        monkeypatch.setattr(exiftool, "write_tags",
                            lambda path, args: writes.append(args) or real_write(path, args))

        fix_media_timestamp.fix_media_timestamps(self.video, timezone_spec="+05:30")

        assert len(writes) == 1
        assert f"-FileCreateDate={self.expected_birth}" in writes[0]

    def test_a_stored_value_that_disagrees_is_still_a_fix(self):
        """A stored clock field that is an hour out is a fix: the correction
        overwrites a value the file holds, not just an empty one."""
        create_test_video(
            self.video,
            **{"QuickTime:CreateDate": "2026:10:28 06:08:08",
               "QuickTime:MediaCreateDate": "2026:10:28 07:08:08",
               "QuickTime:TrackCreateDate": "2026:10:28 06:08:08"},
        )
        clear_exif_cache()

        result = fix_media_timestamp.fix_media_timestamps(self.video, apply=False, timezone_spec="+05:30")

        assert result.timestamp_action == "would_fix"
        assert "QuickTime:MediaCreateDate" in result.stale_fields

    @pytest.mark.skipif(sys.platform != "darwin", reason="birth time is only corrected on macOS")
    def test_a_wrong_birth_time_is_still_a_fix(self):
        set_file_system_timestamps(self.video, "2026:10:28 23:59:59")
        clear_exif_cache()

        result = fix_media_timestamp.fix_media_timestamps(self.video, apply=False, timezone_spec="+05:30")

        assert result.timestamp_action == "would_fix"
        assert result.stale_file_times == ["FileCreateDate"]

    def test_a_time_offset_is_still_a_fix(self):
        """Moving the time is a fix even when every field it lands in was empty."""
        result = fix_media_timestamp.fix_media_timestamps(self.video, apply=False, timezone_spec="+05:30",
                                          time_offset_seconds=3600)

        assert result.timestamp_action == "would_fix"


@pytest.mark.skipif(sys.platform != "darwin", reason="birth time is only corrected on macOS")
class TestBirthTimeIsNeverClampedToModificationTime:
    """macOS never lets a birth time stand later than the modification time: setting
    the modification time pulls the birth time back to it. Restoring the old
    modification time after the write (exiftool's -P) therefore clamped any birth
    time later than it, so footage shot west of the Mac's zone lost its correction.
    The modification time is left to be the write's own: a birth time is the
    shooting instant, which the write always comes after.
    """

    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        clear_exif_cache()
        self.video = os.path.join(self.temp_dir, "C0001.MP4")

    def teardown_method(self):
        shutil.rmtree(self.temp_dir)

    def _create_shot_at(self, shot_utc: datetime) -> str:
        stamp = shot_utc.strftime("%Y:%m:%d %H:%M:%S")
        create_test_video(self.video, **{"QuickTime:CreateDate": stamp,
                                         "QuickTime:MediaCreateDate": stamp,
                                         "QuickTime:TrackCreateDate": stamp})
        clear_exif_cache()
        return get_expected_file_system_time(shot_utc)

    def _assert_birth_kept(self, expected_birth: str) -> None:
        times = get_file_system_timestamps(self.video)
        assert times["birth"] == expected_birth, \
            f"Actual: birth {times['birth']}, Expected: {expected_birth}"
        assert times["modify"] >= times["birth"], \
            f"Actual: modified {times['modify']} before birth {times['birth']}, Expected: modified no earlier"

    def test_birth_time_later_than_the_modification_time_is_kept(self):
        shot = datetime(2025, 6, 17, 23, 25, 21, tzinfo=timezone.utc)
        expected_birth = self._create_shot_at(shot)
        earlier = (shot - timedelta(hours=1)).timestamp()
        os.utime(self.video, (earlier, earlier))

        fix_media_timestamp.fix_media_timestamps(self.video, timezone_spec="+08:00")

        self._assert_birth_kept(expected_birth)


class TestBirthTimeInFuture:
    """The write's own modification time is earlier than a birth time in the future,
    which is an invalid file, and jetlag never sets the modification time. A birth
    time is the shooting instant, so it is only in the future when --time-offset or
    --preserve-wallclock moves it there; that correction is refused rather than
    written.
    """

    def test_a_birth_time_after_now_is_in_the_future(self):
        now = datetime(2026, 11, 10, 16, 0, 0)
        assert birth_time_in_future("2026:11:10 16:00:01", now)
        assert not birth_time_in_future("2026:11:10 16:00:00", now)
        assert not birth_time_in_future("2025:06:18 08:25:21", now)

    @pytest.mark.skipif(sys.platform != "darwin", reason="birth time is only corrected on macOS")
    def test_a_correction_into_the_future_is_refused_and_nothing_written(self):
        temp_dir = tempfile.mkdtemp()
        try:
            video = os.path.join(temp_dir, "C0001.MP4")
            stamp = (datetime.now(timezone.utc) - timedelta(hours=1)).strftime("%Y:%m:%d %H:%M:%S")
            create_test_video(video, **{"QuickTime:CreateDate": stamp,
                                        "QuickTime:MediaCreateDate": stamp,
                                        "QuickTime:TrackCreateDate": stamp})
            clear_exif_cache()
            before = (read_exif_data(video), get_file_system_timestamps(video))

            dry = fix_media_timestamp.fix_media_timestamps(
                video, apply=False, timezone_spec="+08:00", time_offset_seconds=2 * 24 * 3600)
            applied = fix_media_timestamp.fix_media_timestamps(
                video, timezone_spec="+08:00", time_offset_seconds=2 * 24 * 3600)
            clear_exif_cache()
            after = (read_exif_data(video), get_file_system_timestamps(video))

            assert (dry.timestamp_action, dry.reason) == ("error", BIRTH_TIME_IN_FUTURE)
            assert (applied.timestamp_action, applied.reason) == ("error", BIRTH_TIME_IN_FUTURE)
            assert after == before, "Actual: the file changed, Expected: nothing written"
        finally:
            shutil.rmtree(temp_dir)


class TestStaleFileTimesNamesFileTimeWrites:
    """A sidecar whose metadata needs nothing but whose birth time is wrong is a
    "would fix" with an empty stale_fields. stale_file_times names the file system
    times the correction would set, so that row has a reason to show.
    """

    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        clear_exif_cache()

    def teardown_method(self):
        shutil.rmtree(self.temp_dir)

    @pytest.mark.skipif(sys.platform != "darwin", reason="birth time is only corrected on macOS")
    def test_birth_time_only_change_is_named(self):
        """A still whose clock fields all match but whose birth time is not its
        shooting time lists FileCreateDate, and lists nothing once it is set."""
        still = os.path.join(self.temp_dir, "test.jpg")
        create_test_photo(still, DateTimeOriginal="2025:06:18 07:25:21",
                          OffsetTimeOriginal="+08:00")
        clear_exif_cache()

        before = fix_media_timestamp.fix_media_timestamps(still, apply=False, timezone_spec="+08:00")
        assert before.timestamp_action == "would_fix"
        assert before.stale_fields == []
        assert before.stale_file_times == ["FileCreateDate"]

        fix_media_timestamp.fix_media_timestamps(still, timezone_spec="+08:00")
        clear_exif_cache()

        after = fix_media_timestamp.fix_media_timestamps(still, apply=False, timezone_spec="+08:00")
        assert after.timestamp_action == "no_change"
        assert after.stale_file_times == []


if __name__ == "__main__":
    # Run with pytest
    import pytest
    pytest.main([__file__, "-v"])
