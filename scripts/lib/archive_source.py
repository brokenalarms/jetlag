"""Act on the source directory once every pipeline file has been processed.

archive — move the source folder to <destination>/<archived-name>, defaulting
          to an in-place rename to "<source> - copied <YYYY-MM-DD>"
archive_files — for a run given a list of files: move each into a folder named
          for its group, inside the source it came from (or a destination),
          keeping its path below the source
delete  — remove only the files given that are cleared for deletion (matched on
          every backup location by verify-card, or accepted by the user), then
          clean up emptied directories. Any other file is kept and reported.
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Collection, Optional

from lib.filesystem import cleanup_empty_parent_dirs


@dataclass
class ArchiveResult:
    action: str  # "archived" | "deleted" | "would_archive" | "would_delete"
    failed: bool
    kept: Optional[int] = None  # delete only: files kept because nothing cleared them


def default_archived_name(source: str, today: Optional[datetime] = None) -> str:
    """The name an archived folder takes when the caller names none."""
    current_date = (today or datetime.now()).strftime("%Y-%m-%d")
    return f"{os.path.basename(os.path.normpath(source))} - copied {current_date}"


def archive_source(
    source: str,
    apply: bool,
    destination: Optional[str] = None,
    archived_name: Optional[str] = None,
) -> ArchiveResult:
    """Move the source folder to destination/archived_name.

    Both parts default to today's in-place archive: the folder stays beside
    where it was and takes the name '<source> - copied <date>'.
    """
    parent = destination or os.path.dirname(os.path.abspath(os.path.normpath(source)))
    name = archived_name or default_archived_name(source)
    target = os.path.join(parent, name)

    if not apply:
        print(f"Would rename: {source} → {target}", file=sys.stderr)
        return ArchiveResult(action="would_archive", failed=False)

    try:
        os.rename(source, target)
        print(f"Archived: {source} → {target}", file=sys.stderr)
        return ArchiveResult(action="archived", failed=False)
    except OSError as e:
        print(f"Read-only source, couldn't archive: {source} ({e})", file=sys.stderr)
        return ArchiveResult(action="archived", failed=True)


def default_group_folder_name(today: Optional[datetime] = None) -> str:
    """The folder archive_files files into when the run names no group."""
    return f"copied {(today or datetime.now()).strftime('%Y-%m-%d')}"


def archive_files(files_by_root: dict[str, list[str]], apply: bool, folder_name: str,
                  destination: Optional[str] = None) -> ArchiveResult:
    """Move each file into <root>/<folder_name>/, keeping its path below its root.

    With destination, files go to <destination>/<folder_name>/ instead. A file
    already at its archived path is left where it is and reported, never
    overwritten; a move that fails (another drive, a read-only card) fails the
    archive and leaves the file. kept counts the files left because of a clash.
    """
    failed = False
    kept = 0
    for root, files in files_by_root.items():
        folder = os.path.join(destination or root, folder_name)
        for file_path in files:
            if not os.path.exists(file_path):
                continue
            target = os.path.join(folder, os.path.relpath(file_path, root))
            if os.path.exists(target):
                print(f"Kept, already archived under that name: {file_path} ({target})", file=sys.stderr)
                kept += 1
                continue
            if not apply:
                print(f"Would move: {file_path} → {target}", file=sys.stderr)
                continue
            try:
                os.makedirs(os.path.dirname(target), exist_ok=True)
                os.rename(file_path, target)
                print(f"Archived: {file_path} → {target}", file=sys.stderr)
            except OSError as e:
                print(f"Couldn't archive: {file_path} ({e})", file=sys.stderr)
                failed = True
    return ArchiveResult(action="archived" if apply else "would_archive", failed=failed, kept=kept)


def delete_files(source: str, files: list[str], apply: bool,
                 cleared: Collection[Path]) -> ArchiveResult:
    """Delete the listed files that are cleared, then clean up empty directories.

    cleared holds the resolved paths verify-card matched on every backup location,
    plus any the user accepted. A listed file outside it is never deleted: the card
    is the last copy of anything not provably backed up.
    """
    if not files:
        print("No files to delete", file=sys.stderr)
        return ArchiveResult(action="would_delete" if not apply else "deleted", failed=False, kept=0)

    failed = False
    cleared = set(cleared)
    kept = [f for f in files if os.path.exists(f) and Path(f).resolve() not in cleared]
    for file_path in kept:
        print(f"Kept, not verified on every backup location: {os.path.relpath(file_path, source)}",
              file=sys.stderr)
    deleting = [f for f in files if f not in kept]

    for file_path in deleting:
        if not os.path.exists(file_path):
            continue

        if not apply:
            print(f"Would delete: {os.path.relpath(file_path, source)}", file=sys.stderr)
            continue

        try:
            os.remove(file_path)
            print(f"Deleted: {os.path.relpath(file_path, source)}", file=sys.stderr)
        except OSError as e:
            print(f"Read-only source, couldn't delete: {file_path} ({e})", file=sys.stderr)
            failed = True

    # Clean up empty directories (only in apply mode)
    if apply:
        cleaned_dirs = set()
        for file_path in deleting:
            parent = os.path.dirname(file_path)
            if parent not in cleaned_dirs and parent != source:
                cleanup_empty_parent_dirs(parent, stop_at=source)
                cleaned_dirs.add(parent)

    return ArchiveResult(
        action="would_delete" if not apply else "deleted",
        failed=failed,
        kept=len(kept),
    )
