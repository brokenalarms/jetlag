"""Setting a file's birth time and asking what a correction would change, for tests.

Setting a birth time uses SetFile, so it works only on macOS.
"""

from __future__ import annotations

import subprocess
from datetime import datetime

from lib.fix_media_timestamp.clock_fields import needed_changes
from lib.fix_media_timestamp.read import BIRTH_TIME_TRACKED
from lib.timestamps.file_times import birth_time_needs_update, get_file_system_timestamps
from lib.timestamps.sources import read_exif_data


def set_file_system_timestamps(file_path: str, timestamp_str: str) -> bool:
    """Set file system birth time

    Note: Only sets birth time, not modification time. Modification time naturally
    reflects when the file was last modified (e.g., by exiftool metadata writes).

    Args:
        file_path: Path to the file
        timestamp_str: Timestamp in format "YYYY:MM:DD HH:MM:SS"

    Returns:
        True if successful, False otherwise
    """
    try:
        # Parse the timestamp
        dt = datetime.strptime(timestamp_str, '%Y:%m:%d %H:%M:%S')

        # Set birth time using SetFile (macOS-specific, requires Xcode Command Line Tools)
        # Format: "MM/DD/YYYY HH:MM:SS"
        setfile_format = dt.strftime('%m/%d/%Y %H:%M:%S')
        subprocess.run(
            ["SetFile", "-d", setfile_format, file_path],
            check=True,
            capture_output=True
        )

        return True
    except (subprocess.CalledProcessError, ValueError) as e:
        import sys
        print(f"Error setting file timestamps: {e}", file=sys.stderr)
        return False


def check_file_system_timestamps_need_update(file_path: str, datetime_original: datetime, preserve_wallclock: bool = False) -> bool:
    """Check if file system birth time needs updating

    Note: Only checks birth time. Modification time naturally changes when files are
    modified (e.g., by exiftool) and shouldn't be artificially set.

    Args:
        file_path: Path to the media file
        datetime_original: datetime object with timezone info
        preserve_wallclock: If True, match wall-clock shooting time instead

    Returns:
        True if birth time needs updating, False otherwise
    """
    current_fs = get_file_system_timestamps(file_path)
    return birth_time_needs_update(current_fs.get("birth", ""), datetime_original, preserve_wallclock)


def determine_needed_changes(file_path: str, datetime_original: datetime, preserve_wallclock: bool = False,
                             write_datetime_original: bool = False,
                             write_zone: bool = False) -> dict:
    """needed_changes() for a file, reading its fields and birth time.

    Args:
        file_path: Path to the media file
        datetime_original: datetime object with timezone info
        preserve_wallclock: If True, preserve wall-clock shooting time for birth time
        write_datetime_original: If True, DateTimeOriginal is a field this correction owns
        write_zone: If True, OffsetTimeOriginal is owned even where DateTimeOriginal is not
    """
    exif = read_exif_data(file_path)
    birth_time_stale = (
        check_file_system_timestamps_need_update(file_path, datetime_original, preserve_wallclock)
        if BIRTH_TIME_TRACKED else False
    )
    return needed_changes(exif, datetime_original, birth_time_stale,
                          write_datetime_original, write_zone)
