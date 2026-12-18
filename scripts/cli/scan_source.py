#!/usr/bin/env python3
"""
Report what a source holds, as JSON lines on stdout.

    --count               {"media_files": 12}
    --timestamped-names   {"has_timestamped_names": true}
    --list                one {"path": ..., "name": ..., "size": ...} per media file

The date check stops at the first dated filename, since a source can be a whole drive.

--list takes any number of folders and files and lists every media file under them
once, in camera order (lib.filesystem.list_media_files), so the app shows the files
exactly as the pipeline will order them. It reads names and sizes only: no file is
opened and no date is read.
"""

import argparse
import json
import os
import sys
from pathlib import Path

from lib.command_line import install_interrupt_handlers
from lib.filesystem import find_media_files, iter_media_files, list_media_files
from lib.timestamps.sources import parse_filename_timestamp


def has_timestamped_names(path: Path, extensions: list[str]) -> bool:
    return any(parse_filename_timestamp(str(f))[0] for f in iter_media_files(str(path), extensions))


def list_records(paths: list[str], extensions: list[str]) -> list[dict]:
    """One record per media file under paths, in camera order."""
    return [{"path": str(f), "name": f.name, "size": os.path.getsize(f)}
            for f in list_media_files(paths, extensions)]


def main() -> int:
    install_interrupt_handlers()
    parser = argparse.ArgumentParser(prog="scan-source.sh",
                                     description="Report a source's media count, filename dates or files")
    parser.add_argument("path", nargs="+", help="Folder to scan; --list takes several folders and files")
    parser.add_argument("--extensions", nargs="+", required=True, help="Media extensions to look for")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--count", action="store_true", help="Report the number of media files")
    mode.add_argument("--timestamped-names", action="store_true",
                      help="Report whether any filename carries a parseable date")
    mode.add_argument("--list", action="store_true",
                      help="List every media file under the paths, one JSON line each, in camera order")
    args = parser.parse_args()

    missing = [p for p in args.path if not os.path.exists(p)]
    if missing:
        print(f"ERROR: {missing[0]} does not exist", file=sys.stderr)
        return 1
    if not args.list and len(args.path) > 1:
        print("ERROR: only --list takes more than one path", file=sys.stderr)
        return 1

    extensions = [e if e.startswith(".") else f".{e}" for e in args.extensions]
    if args.list:
        for record in list_records(args.path, extensions):
            print(json.dumps(record))
        return 0

    path = Path(args.path[0])
    if args.count:
        print(json.dumps({"media_files": len(find_media_files(str(path), extensions))}))
    else:
        print(json.dumps({"has_timestamped_names": has_timestamped_names(path, extensions)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
