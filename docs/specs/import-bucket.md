# Import: files in groups

## Goal

Today an import is one source folder, one zone and one group. A trip that crosses zones
has to be split by hand before Jetlag sees it: the user drags the clips shot in each
zone into a folder of their own, then imports each folder with its own zone and group,
one run at a time.

This replaces the source path with the files themselves. The user adds folders or files,
sees every file as a thumbnail or a row, and works with **groups**: a group is a set of
files with one zone and one group name. Every file starts in one group, so the usual
import (one card, one zone) is today's import with a preview of what it will take. When a
card crossed zones, the user moves the files of the other place into a new group, by
selection or by drag, and one click imports each group as its own run. The archive step
then files each group's originals into a folder named after it, on the card they came
from.

## Why files, not dates

The camera's date is what is being corrected, so it can't decide which zone a file
belongs to. A clock left on the previous zone puts a clip shot just after a flight on
the wrong day, and a clock that was never set can be off by any amount. What the camera
does get right is its order: it numbers files with a counter (`C0001`, `GOPR0042`), so the
files of one place are a contiguous run in filename order, whatever their dates say. The
user decides which group a file belongs to by looking at the files themselves, in camera
order; a file's date is shown only as a hint.

## Adding files

- **Add…** opens the system open panel, which accepts folders and files with multiple
  selection. Space previews a file there with Quick Look, as in Finder, so choosing what
  to add needs nothing of Jetlag's own.
- Dropping folders or files from Finder onto the Import card adds them the same way.
- The profile's saved `source_dir`, when it has one, is added when a session starts, so a
  fixed card reader path still works with no clicks.
- A folder is read recursively for the profile's extensions, as the source folder is
  today. A file already added (directly or through its folder) is not added again. The
  added folders and files are shown as chips above the files, each removable.

Listing reads names, sizes and modification times only, in one walk that skips hidden
entries and packages; it never opens a file, so a whole card lists at once.

## The files

Every file is shown in camera order: by source, then by filename with the counter
compared as a number, so `C0999` comes before `C1000`.

- **Two views**, switched with a Thumbnails / Details control: a grid of thumbnails, each
  with its name, date and length; or rows with a small thumbnail, name, date on file,
  length and size. Everything below works the same in both.
- Thumbnails come from the system (`QLThumbnailGenerator`), made as rows scroll into view
  and cached for the session. No script reads the files for them.
- **Space** opens the selected file in the Quick Look panel, as Finder does, so the clip
  itself shows where a place changed when its date can't be trusted.

### Selecting

Selection works with the mouse alone; the keyboard only adds shortcuts.

- Every file has a **checkbox** (on the thumbnail's corner, or at the start of the row).
  Ticking one adds that file to the selection.
- **Shift-ticking** a checkbox ticks every file between it and the last one ticked, in
  that group. A run of 160 clips is two ticks.
- Each group's header has **Select all**, for that group. **Unselect all** is in the
  selection bar, which shows whenever anything is selected, and clears every group.
- Click, shift-click and cmd-click on a thumbnail or row select as in Finder, for those
  who use them.

When anything is selected, a bar above the files shows the count and the actions:
**New group with selection**, a **Move to** pop-up listing the other groups, **Remove
from import** and **Unselect all**. Every action is a visible control. The same commands
are in the menu bar with shortcuts (New Group with Selection is ⌃⌘N, as Finder's New
Folder with Selection), but nothing is only in a menu, and there is no context menu.

### Groups

- **Every file starts in the first group.** Its zone and name are set as the zone and
  Organize group are today. A one-group import needs nothing more.
- **New group with selection** makes a group from the selection and asks for its zone
  and name. **+ New group**, below the groups, makes an empty one, which shows "Tick files
  and choose Move to, or drag them here" until it has files. **Move to** moves the
  selection into a group.
- **Drag and drop** moves files between groups that already exist, in either view: drag
  a file, or any file of the selection to drag all of it, onto another group. Dragging is
  a shortcut, never the only way: a group is never created by a drop.
- Files stay in camera order inside every group, whatever order they were moved in.
- A group emptied by moving or removing its files goes away; the first group, and a new
  empty one that hasn't had files yet, are kept.
- **Remove from import** takes the selected files out. They are not imported and not
  archived: they stay where they are on the card. Undo is offered until the next change.
- Each group's header shows its first and last file and its count ("C0213 to C0375 · 163
  files"). The run is not ready until every group has a zone.

Groups are this session's only. Nothing is saved to the profiles file.

## The run

Every group is a run of its own, with one zone, exactly as the pipeline works today.
Zones are never mixed in one `media-pipeline` run.

- `media-pipeline` takes `--files-from PATH`: a file listing the paths to process, one per
  line, in place of walking `--source`. `--source` is still given, as the root the archive
  step works under. Without `--files-from` a run is exactly as today.
- Run and Preview run the groups one after another, in order, each with its own
  `--files-from`, `--timezone` and `--group`. The Files panel shows every group's rows,
  each under a header naming its group and zone.
- The dry-run check (an apply needs a preview of exactly these settings) covers all the
  groups: changing any group makes the preview stale.
- A batch check that refuses (camera mismatch, a protected file, an existing zone to
  relabel) stops before the next group starts, and the alert names the group. Groups
  already applied stay applied; running again re-checks them for free, because the
  correction is idempotent.
- Cancel stops the running group and starts no more.

## Archive Source

Each group's originals are filed into a folder named after the group, so the card ends
up grouped the same way as the library.

- **On the card (the default).** Each group's files move into `<source>/<group>/` on the
  source they came from, keeping their names. A card that held Japan and Korea ends with
  `Japan/` and `Korea/` side by side, mirroring `Source Video/Sony/2025/Japan/…` and
  `…/Korea/…` in the library. A move on one volume is a rename, so nothing is copied.
- **To one folder.** For sources spread over several drives, the user can choose one
  archive folder instead: every group's files go to `<chosen>/<group>/`. Files on the
  same drive as that folder are moved; files on another drive are copied, the copy is
  checked by size and data hash, and only then is the original removed.
- The card lists where each group goes before the run, and reports each group's result.
- A file already at the destination under that name is left in place and reported,
  never overwritten.
- `archive-source` takes `--files-from` and `--group` (the files and folder of one group)
  and is run once per group, like the pipeline. With neither it behaves as today.
- The delete action (verified against backup locations) is unchanged: it works per file
  already.

## Copy

Lead with the outcome. The Import card's empty state: "Add folders or files from every
card. Move the clips of each place into its own group, and each group gets its own local
time and folder."

## Out of scope

- Several zones in one pipeline run, and assigning a zone from a file's date.
- Several profiles in one import. An import is one camera, as today; files from another
  camera are caught by the existing `camera_mismatch` check.
- Saving groups between sessions. A card is imported once.

## Phases

The work comes in two parts. The first replaces today's single source folder and stands
on its own: if several groups turn out too complicated in use, it is still the import,
and a trip that crossed zones is imported one folder at a time as now.

### Part 1: one group

1. Scripts: `--files-from` on `media-pipeline`. Tests: only the listed files are
   processed; a listed file outside `--source` is refused; a run without it is unchanged
   (existing suite).
2. Scripts: `--files-from` and `--group` on `archive-source`, in place on the card.
   Tests: the listed files land in `<source>/<group>/` and the rest of the card is
   untouched; a name collision leaves the file and reports it.
3. App: adding folders and files (open panel, drop, the profile's `source_dir`), the
   file list in camera order with the Thumbnails / Details views, Quick Look, checkboxes
   with shift-ticking, Select all / Unselect all, and Remove from import. One group,
   whose zone and name are today's zone and Organize group.
4. App: Archive Source into the group folder on the card, with the preview of where
   files go.

### Part 2: several groups

5. App: New group with selection, + New group, Move to, the menu bar commands, drag and
   drop between groups in both views, and
   running the groups in turn, with the Files panel headed by group.
6. Scripts and app: archiving to one folder across drives. Tests: a copy is verified
   before the original is removed; a copy that fails the check leaves the original.
