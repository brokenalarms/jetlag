#!/usr/bin/env python3
"""
media-pipeline.sh
Orchestrates media processing: ingest from source, process, output to target.

Usage: media-pipeline.sh --profile PROFILE [--group GROUP] [OPTIONS]
       media-pipeline.sh --source DIR --target DIR [--group GROUP] [OPTIONS]

Command line for lib/media_pipeline/, which runs
INGEST (always) → [tag] → [fix-timestamp] → OUTPUT (always) → [gyroflow] → [archive-source].
"""

from __future__ import annotations

import argparse
import sys

from cli.verify_card import location_arg
from lib.command_line import add_timezone_args, attach_negative_option_values, install_interrupt_handlers
from lib.media_pipeline import WORKING_DIR_NAME, WorkingDir, cancel_handler, emit_event, run


def build_parser():
    """Build the argument parser for media-pipeline."""
    parser = argparse.ArgumentParser(
        prog="media-pipeline.sh",
        description="Orchestrates video timestamp fixing and organization into date-based folders."
    )
    parser.add_argument("--profile", help="Profile from media-profiles.yaml")
    parser.add_argument("--source", action="append",
                        help="Folder containing media files; repeat for each. With --files-from, the roots "
                             "the listed files live under, which the archive step works in")
    parser.add_argument("--files-from", metavar="LIST",
                        help="A text file listing the media files to process, one path per line, in place "
                             "of every media file under --source. Each must be under a --source")
    parser.add_argument("--target", help="Target directory for organized files")
    parser.add_argument("--extensions", nargs="+", help="File extensions to process (e.g. .mp4 .mov); overrides the profile's file_extensions")
    add_timezone_args(parser, "--location")
    parser.add_argument("--group", help="Optional group folder name substituted for {{GROUP}} in the profile's folder_template, or inserted between year and date by default (e.g., 'Japan' → YYYY/Japan/YYYY-MM-DD). Without it, the {{GROUP}} folder is left out")
    parser.add_argument("--apply", action="store_true", help="Apply changes (default: dry run)")
    parser.add_argument("--verbose", "-v", action="store_true", help="Show detailed processing info")
    parser.add_argument(
        "--tasks", nargs="*",
        choices=["tag", "gyroflow", "archive-source"],
        default=["tag", "gyroflow"],
        help="Optional pipeline steps to run (default: tag, gyroflow). Ingest, fix-timestamp and output always run."
    )
    parser.add_argument(
        "--source-action",
        choices=["archive", "delete"],
        default="archive",
        help="Action for source after processing (default: archive). Requires archive-source in --tasks."
    )
    parser.add_argument(
        "--archive-destination",
        help="Directory to move the archived source folder into (default: where the source already is)."
    )
    parser.add_argument(
        "--archived-name",
        help="Name for the archived source folder (default: '<source> - copied <YYYY-MM-DD>')."
    )
    parser.add_argument(
        "--backup-location", action="append", type=location_arg, default=[], metavar="NAME=ROOT",
        help="A backup location the source is verified against before --source-action delete "
             "removes anything; repeat for each. Only files on every location are deleted."
    )
    parser.add_argument(
        "--copy-companion-files", action="store_true",
        help="Also copy companion files (matching profile companion_extensions) to target."
    )
    parser.add_argument(
        "--infer-from-filename", action="store_true",
        help="Use filename timestamp as source of truth instead of EXIF metadata. Requires --timezone."
    )
    parser.add_argument(
        "--time-offset", type=int, default=None,
        help="Seconds to add/subtract from source timestamp (for clock correction). Requires --timezone."
    )
    parser.add_argument(
        "--update-filename-dates", action="store_true",
        help="Rename files to reflect corrected timestamps after fix-timestamp."
    )
    parser.add_argument(
        "--force-timezone", action="store_true",
        help="Override existing timezone in DateTimeOriginal with --timezone. Without this flag, the pipeline stops when a provided-vs-embedded conflict is detected."
    )
    parser.add_argument(
        "--overwrite", action="store_true",
        help="Replace files already at the organize destination. Without this flag, a destination already holding a different file is left alone and reported as a conflict."
    )
    parser.add_argument(
        "--allow-camera-mismatch", action="store_true",
        help="Import files whose camera Make/Model differs from the profile's. Their camera fields are left as the camera wrote them. Without this flag, an apply stops when such files are found."
    )
    parser.add_argument(
        "--unlock-protected", action="store_true",
        help="Import source files that are protected (locked, e.g. by a camera's Protect). Their copies in the target come out unlocked; the source files keep their lock. Without this flag, an apply stops when protected files are found."
    )
    parser.add_argument(
        "--allow-mixed-timezones", action="store_true",
        help="Allow processing files with different embedded timezones in a single batch. Without this flag, the pipeline stops when mixed timezones are detected."
    )
    parser.add_argument("--tags", help="Comma-separated Finder tags (overrides profile tags)")
    parser.add_argument("--make", help="EXIF camera make (overrides profile exif.make)")
    parser.add_argument("--model", help="EXIF camera model (overrides profile exif.model)")
    parser.add_argument(
        "--gyroflow-preset",
        help='JSON string overriding gyroflow stabilization preset from config (e.g. \'{"stabilization": {"max_zoom": 110.0}}\')'
    )
    parser.add_argument(
        "--working-dir",
        default=None,
        help=f"Working directory for intermediate files (default: <target>/{WORKING_DIR_NAME})"
    )
    return parser


def main():
    """Main entry point."""
    working_dir = WorkingDir()
    install_interrupt_handlers(cancel_handler(working_dir))

    run(build_parser().parse_args(attach_negative_option_values(sys.argv[1:])), working_dir)


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except Exception as e:
        emit_event("pipeline_error", message=str(e))
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)
