"""
macOS file-system timestamp operations.

Reads file birth time with macOS's stat -f, and works out what it should be.
Reading works only on macOS and should be conditionally imported.
"""

import subprocess
from datetime import datetime
from typing import Dict


def get_file_system_timestamps(file_path: str) -> Dict[str, str]:
    """Get file system timestamps (birth time and modification time)"""
    try:
        # Get birth time (creation time)
        birth_result = subprocess.run(
            ["stat", "-f", "%SB", "-t", "%Y:%m:%d %H:%M:%S", file_path],
            capture_output=True, text=True, check=True
        )
        birth_time = birth_result.stdout.strip()

        # Get modification time
        mod_result = subprocess.run(
            ["date", "-r", file_path, "+%Y:%m:%d %H:%M:%S"],
            capture_output=True, text=True, check=True
        )
        mod_time = mod_result.stdout.strip()

        return {"birth": birth_time, "modify": mod_time}
    except subprocess.CalledProcessError:
        return {"birth": "", "modify": ""}


def get_expected_file_system_time(datetime_original: datetime, preserve_wallclock: bool = False) -> str:
    """Calculate what file system timestamp should be

    Default: Convert to current timezone for consistent display
    Example: Shot at 10:29 in +08:00, viewing in +09:00 -> file timestamp should be 11:29

    With preserve_wallclock: Use shooting time directly
    Example: Shot at 10:29 -> file timestamp should be 10:29

    Args:
        datetime_original: datetime object with timezone info
        preserve_wallclock: If True, preserve wall-clock shooting time

    Returns:
        Timestamp string in format "YYYY:MM:DD HH:MM:SS"
    """
    if preserve_wallclock:
        # Use shooting time directly (wall-clock time)
        return datetime_original.strftime('%Y:%m:%d %H:%M:%S')
    else:
        # Convert to current local timezone for consistent display
        # This ensures file timestamp matches what Keys:CreationDate displays
        local_dt = datetime_original.astimezone()
        return local_dt.strftime('%Y:%m:%d %H:%M:%S')


def birth_time_in_future(expected_birth: str, now: datetime) -> bool:
    """Whether expected_birth ("YYYY:MM:DD HH:MM:SS", local) is later than now.

    A write leaves the modification time at the moment of the write, so a birth time
    later than that would stand after the modification time: an invalid file.
    """
    return datetime.strptime(expected_birth, '%Y:%m:%d %H:%M:%S') > now


def birth_time_needs_update(current_birth: str, datetime_original: datetime,
                            preserve_wallclock: bool = False) -> bool:
    """Whether a birth time read as current_birth ("YYYY:MM:DD HH:MM:SS", or "" when
    unknown) is more than a minute from what datetime_original makes it."""
    expected_time = get_expected_file_system_time(datetime_original, preserve_wallclock)

    # Parse expected timestamp
    try:
        expected_dt = datetime.strptime(expected_time, '%Y:%m:%d %H:%M:%S')
    except ValueError:
        return True  # Can't parse expected time, assume update needed

    # Check birth time (essential for video editor import)
    if current_birth:
        try:
            birth = datetime.strptime(current_birth, '%Y:%m:%d %H:%M:%S')
            diff = abs((birth - expected_dt).total_seconds())
            # Allow 60 second tolerance - matches bash version behavior
            # Small differences from file copies or system timing shouldn't trigger updates
            return diff > 60
        except ValueError:
            return True  # Can't parse, assume update needed

    # Birth time missing or invalid
    return True
