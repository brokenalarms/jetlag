#!/usr/bin/env python3
"""
archive-source.sh
Acts on the source directory after all pipeline files have been processed.

Command line for lib/archive_source.py; prints the result as @@key=value lines.

Modes:
  archive — move the source folder to <destination>/<archived-name>, defaulting
            to an in-place rename to "<source> - copied <YYYY-MM-DD>". With
            --files-from, move only the listed files, each into <source>/<group>/
            (or <destination>/<group>/), keeping its path below its source
  delete  — remove the files passed via --files that verify-card matches on every
            --location, or that --accept names; keep and report the rest, then clean
            empty dirs
"""

import argparse
import os
import sys
from pathlib import Path

from cli.results import emit_result
from cli.verify_card import location_arg
from lib.archive_source import archive_files, archive_source, default_group_folder_name, delete_files
from lib.command_line import install_interrupt_handlers
from lib.exiftool import exiftool
from lib.verify_card import cleared_files, verify_card


def read_listed_files(list_path: str, sources: list[str]) -> dict[str, list[str]]:
    """The listed files grouped by the source each lies under, or exit naming the first
    file that is missing or under no source."""
    try:
        with open(list_path, encoding="utf-8") as handle:
            lines = [line.rstrip("\n") for line in handle if line.strip()]
    except OSError as error:
        print(f"ERROR: Could not read --files-from list {list_path}: {error.strerror}", file=sys.stderr)
        sys.exit(1)
    roots = {source: os.path.realpath(source) for source in sources}
    files_by_root: dict[str, list[str]] = {}
    for line in lines:
        path = os.path.abspath(line)
        if not os.path.isfile(path):
            print(f"ERROR: Listed file not found: {line}", file=sys.stderr)
            sys.exit(1)
        real = os.path.realpath(path)
        under = [s for s, r in roots.items() if os.path.commonpath([real, r]) == r]
        if not under:
            print(f"ERROR: Listed file is under no --source: {line}", file=sys.stderr)
            sys.exit(1)
        root = max(under, key=lambda s: len(roots[s]))
        if path not in files_by_root.setdefault(root, []):
            files_by_root[root].append(path)
    return files_by_root


def main():
    """Main entry point."""
    install_interrupt_handlers()

    parser = argparse.ArgumentParser(
        prog="archive-source.sh",
        description="Act on source directory after pipeline processing."
    )
    parser.add_argument("--source", required=True, action="append",
                        help="Source directory to act on; with --files-from, repeat for each source "
                             "the listed files live under")
    parser.add_argument("--files-from", metavar="LIST",
                        help="Archive only the files this text file lists, one path per line, into a "
                             "folder named by --group inside the source each came from")
    parser.add_argument("--group",
                        help="With --files-from: the folder the listed files go into "
                             "(default: 'copied <YYYY-MM-DD>')")
    parser.add_argument(
        "--action",
        choices=["archive", "delete"],
        default="archive",
        help="Action to take on source (default: archive)",
    )
    parser.add_argument(
        "--files",
        nargs="*",
        default=[],
        help="File paths to delete (required for delete action)",
    )
    parser.add_argument(
        "--destination",
        help="Directory to move the archived folder into (default: where the source already is)",
    )
    parser.add_argument(
        "--archived-name",
        help="Name for the archived folder (default: '<source> - copied <YYYY-MM-DD>')",
    )
    verify = parser.add_argument_group(
        "delete", "A file is deleted only when verify-card matches it on every --location, "
                  "or --accept names it")
    verify.add_argument("--location", action="append", type=location_arg, default=[],
                        metavar="NAME=ROOT", help="A backup location to verify against; repeat for each")
    verify.add_argument("--media-extensions", nargs="+", default=[],
                        help="Extensions verify-card checks (required with --location)")
    verify.add_argument("--companion-extensions", nargs="*", default=[],
                        help="Extensions of companion files (.lrv, .thm ...)")
    verify.add_argument("--include-companions", action="store_true",
                        help="Verify companion files too, so they can be deleted")
    verify.add_argument("--ignore-paths", nargs="*", default=[],
                        help="Folder names verify-card does not check (e.g. MISC)")
    verify.add_argument("--accept", nargs="*", default=[],
                        help="Files to delete without verification: the user has accepted them")
    parser.add_argument("--apply", action="store_true", help="Apply changes (default: dry run)")
    parser.add_argument("--verbose", "-v", action="store_true", help="Show detailed info")

    args = parser.parse_args()

    sources = list(dict.fromkeys(args.source))
    for source in sources:
        if not os.path.isdir(source):
            print(f"ERROR: Source directory not found: {source}", file=sys.stderr)
            sys.exit(1)

    if args.files_from:
        if args.action != "archive":
            print("ERROR: --files-from is for --action archive; delete takes --files", file=sys.stderr)
            sys.exit(1)
        files_by_root = read_listed_files(args.files_from, sources)
        result = archive_files(files_by_root, args.apply, args.group or default_group_folder_name(),
                               destination=args.destination)
        emit_result(result)
        sys.exit(1 if result.failed else 0)

    if len(sources) > 1:
        print("ERROR: only --files-from takes more than one --source", file=sys.stderr)
        sys.exit(1)
    source = sources[0]

    if args.action == "archive":
        result = archive_source(
            source, args.apply,
            destination=args.destination,
            archived_name=args.archived_name,
        )
        emit_result(result)
        sys.exit(1 if result.failed else 0)

    if args.action == "delete":
        if not args.files:
            print("ERROR: --files is required for delete action", file=sys.stderr)
            sys.exit(1)
        if not args.location and not args.accept:
            print("ERROR: delete needs --location to verify against, or --accept", file=sys.stderr)
            sys.exit(1)
        if args.location and not args.media_extensions:
            print("ERROR: --media-extensions is required with --location", file=sys.stderr)
            sys.exit(1)
        cleared = {Path(f).resolve() for f in args.accept}
        if args.location:
            try:
                report = verify_card(Path(source), args.location, args.media_extensions,
                                     args.companion_extensions, args.include_companions,
                                     args.ignore_paths)
            finally:
                exiftool.close()
            cleared |= cleared_files(report, Path(source))
        result = delete_files(source, args.files, args.apply, cleared)
        emit_result(result)
        sys.exit(1 if result.failed else 0)


if __name__ == "__main__":
    main()
