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
order. No date is read or shown while grouping, not even as a hint: the thumbnail and
Quick Look of the clip itself are what show where a place changed.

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

The list comes from a script: `scan-source --list PATH… --extensions …` prints one JSONL
record per media file (path, name, size), already in camera order and with duplicates
dropped. It reads names and sizes only, in one walk
that skips hidden entries and packages, so a whole card lists at once. The app shows the
records; it doesn't walk, filter or sort anything itself.

## The files

Every file is shown in camera order, as `scan-source --list` gives it: by source, then by
filename with the counter compared as a number, so `C0999` comes before `C1000`. The
pipeline orders a run's files the same way, from the same code.

- **Two views**, switched with a Thumbnails / Details control: a grid of thumbnails, each
  with its name; or rows with a small thumbnail, name, folder and size. Everything below
  works the same in both.
- Thumbnails come from the system (`QLThumbnailGenerator`), made as rows scroll into view
  and cached for the session. They and Quick Look are display only: they set no
  parameter and nothing reads them back.
- **Space** opens the selected file in the Quick Look panel, as Finder does, so the clip
  itself shows where a place changed.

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

- A new group starts with no zone and the name "Group 2", "Group 3", and so on. Jetlag
  doesn't guess a place for it from the files. Picking its zone fills its name with the
  zone's country ("Asia/Seoul" gives "South Korea", from the countries the timezone
  picker already knows), unless the user has typed a name; the name stays editable. A
  zone shared by several countries gives its city instead.

Groups are this session's only. Nothing is saved to the profiles file.

## The app builds command lines

Everything above is a way of building command lines. The app does no data processing of
its own: what it shows comes from script output, and what it does is run scripts with
parameters. Every control maps to a parameter:

| In the app | On the command line |
|---|---|
| Profile | `--profile NAME` |
| Added folders and files | `--source PATH`, once for each; the roots archiving works under |
| The files list | the output of `scan-source --list` over those sources |
| A group's files (ticks, Move to, drag) | `--files-from LIST`: a text file the app writes, one path per line |
| Remove from import | the file is left out of every `--files-from` list |
| A group's zone | `--timezone ZONE` |
| A group's name | `--group NAME` |
| Organize destination | `--target PATH` |
| Archive Source on the card | `--tasks … archive-source` |
| Archive to one folder | `--archive-destination PATH` |
| Preview / Apply | without or with `--apply` |
| Answers to batch-check alerts | the check's assent flag, as today |
| Run with several groups | one command line per group, each run only if the one before it succeeded, as with `&&` |

- **Show commands**, beside Run, reveals the exact command lines for the current
  settings, in a form that can be copied into Terminal. Running them there gives the
  same result as Run; that is the test of the split.
- The dry-run check compares these command lines, as it compares the arguments today.
- Thumbnails, Quick Look, selection and the view toggle are the only things with no
  parameter, because they change nothing.

## The run

Every group is a run of its own, with one zone, exactly as the pipeline works today.
Zones are never mixed in one `media-pipeline` run.

- `media-pipeline` takes `--source` repeatably and `--files-from PATH`: a file listing the
  paths to process, one per line, in place of walking the sources. Every listed file must
  be under one of the `--source` roots, which are what archiving works under. Without
  `--files-from` a run is exactly as today.
- Run and Preview run the groups' command lines one after another, in order. The Files
  panel shows every group's rows, each under a header naming its group and zone.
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
- The pipeline's archive step works on the run's `--files-from` list and `--group`, so a
  group's command line archives that group. `archive-source` run on its own takes the same
  `--source`, `--files-from` and `--group`. With neither it behaves as today.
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

1. Scripts: `scan-source --list`, and repeated `--source` and `--files-from` on
   `media-pipeline`. Tests: the list is in camera order (`C0999` before `C1000`) with a
   file added twice listed once; only the listed files are processed; a listed file
   under no `--source` is refused; a run without `--files-from` is unchanged (existing
   suite).
2. Scripts: `--files-from` and `--group` on `archive-source`, in place on the card.
   Tests: the listed files land in `<source>/<group>/` and the rest of the card is
   untouched; a name collision leaves the file and reports it.
3. App: adding folders and files (open panel, drop, the profile's `source_dir`), the
   file list in camera order with the Thumbnails / Details views, Quick Look, checkboxes
   with shift-ticking, Select all / Unselect all, Remove from import, and Show
   commands. One group, whose zone and name are today's zone and Organize group. Tests:
   each control produces its parameter in the command line, and nothing else changes it.
4. App: Archive Source into the group folder on the card, with the preview of where
   files go.

### Part 2: several groups

5. App: New group with selection, + New group, Move to, the menu bar commands, drag and
   drop between groups in both views, and
   running the groups in turn, with the Files panel headed by group.
6. Scripts and app: archiving to one folder across drives. Tests: a copy is verified
   before the original is removed; a copy that fails the check leaves the original.
