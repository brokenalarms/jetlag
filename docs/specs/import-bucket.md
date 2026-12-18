# Import bucket and batches

## Goal

Today an import is one source folder, one zone and one group. A trip that crosses zones
has to be split by hand before Jetlag sees it: the user drags the clips shot in each
zone into a folder of their own, then imports each folder with its own zone and group,
one run at a time.

This replaces that with a **bucket**: the user adds any mix of folders and files, sees
every file in the order the camera shot it, and splits the files into **batches**. A
batch is a run of files with one zone and one group. One click then imports every batch,
each as its own run, and the archive step files each batch's originals into a folder
named after its group, on the card they came from.

## Why files, not dates

The camera's date is what is being corrected, so it can't decide which zone a file
belongs to. A clock left on the previous zone puts a clip shot just after a flight on
the wrong day, and a clock that was never set can be off by any amount. What the camera
does get right is its order: it numbers files with a counter (`C0001`, `GOPR0042`,
`DJI_0123`), so the files of one zone are a contiguous run in filename order, whatever
their dates say. Batches are therefore made from folders and from runs of filenames,
never from dates. A file's date is shown beside it only as a hint for where a run ends.

## The bucket

The Import card holds a list of sources in place of the single source path.

- **Add…** opens the system open panel, which accepts folders and files with multiple
  selection. Space previews a file there with Quick Look, as in Finder, so picking
  what to add needs nothing of Jetlag's own. Dropping folders or files from Finder onto
  the card adds them the same way, as a shortcut; it is the same list of URLs as the
  panel returns, not a second way of working.
- Each entry shows its name, path and number of media files for the profile's
  extensions. A folder is read recursively, as the source folder is today.
- An entry can be removed. Adding a file already covered by a folder in the bucket
  (or the same entry twice) adds nothing.
- The profile's saved `source_dir`, when it has one, is the first entry of a new
  session, so a fixed card reader path still works with no clicks.
- Files whose extension isn't the profile's are not added; the entry counts what was
  left out ("3 files not for this profile").

Listing the bucket reads names, sizes and modification times only, in one walk that
skips hidden entries and packages. It never opens a file, so a whole card lists at once.

## Batches

Below the bucket, every file is listed in camera order: by source, then by filename
with the counter compared as a number, so `C0999` comes before `C1000`. Each file shows
its folder and the date its file system records. The list is divided into batches.

- **A new source starts as one batch**, so a folder that is already one zone (today's
  way of working) needs no splitting at all.
- **Split before a file** starts a new batch at that file, through the end of the
  current batch. This is the one gesture for a card that crossed a zone: find the first
  clip of the new place, split there.
- **Merge with the batch above** undoes a split.
- A batch can also be made from a selection (shift-click a range, or a source in the
  bucket), for files that aren't contiguous.
- Each batch has a **zone** (the existing timezone picker) and a **group** (the folder
  name Organize files it under, and Archive files its originals under). The group field
  suggests the groups already used in this session.
- A batch header shows its first and last file, its file count and the range of dates
  on its files ("C0213 to C0375 · 163 files · files dated 8 Oct to 14 Oct"). The rows
  either side of each split are always shown, so the user can check the boundary;
  the rest of a batch is collapsed to "157 more".
- **Space** opens the selected file in Quick Look, as Finder does, so the clip itself
  shows where a place changed when its date can't be trusted.
- **Remove from import** (Delete) takes the selected files out of the list. They are not
  imported and not archived: they stay on the card where they are. A folder added to the
  bucket is how a lot of files come in; removing rows from the list is how the few
  unwanted ones go out, so the bucket has no file-level editing of its own.
- Every file left in the list is in exactly one batch. The run is not ready until every
  batch has a zone.

Batches are this session's only. Nothing is saved to the profiles file.

## The run

Every batch is a run of its own: one zone per run, exactly as the pipeline works today.
Mixing zones in one `media-pipeline` run is not attempted.

- `media-pipeline` takes `--files-from PATH`: a file listing the paths to process, one
  per line, in place of walking `--source`. `--source` is still given, as the root the
  archive step works under. Without `--files-from` the run is exactly as today.
- Run and Preview run the batches one after another, in list order, each with its own
  `--files-from`, `--timezone` and `--group`. The Files panel shows every batch's rows,
  each under a header naming its group and zone.
- The dry-run check (an apply needs a preview of exactly these settings) covers the
  whole set of batches: changing any batch makes the preview stale.
- A batch check that refuses (camera mismatch, a protected file, an existing zone to
  relabel) stops before the next batch starts. The alert names the batch; the batches
  already applied stay applied, and running again re-checks them for free, because the
  correction is idempotent.
- Cancel stops the running batch and starts no more.

## Archive Source

Today the step renames the one source folder in place, or moves it to a chosen
destination. With batches, each batch's originals are filed into a folder named after
its group, so the card ends up grouped the same way as the library.

- **On the card (the default).** Each batch's files move into `<source>/<group>/` on
  the source they came from, keeping their names. A card that held Japan and Korea
  ends with `Japan/` and `Korea/` beside each other, mirroring
  `Source Video/Sony/2025/Japan/…` and `…/Korea/…` in the library. A move on one
  volume is a rename, so nothing is copied.
- **To one folder.** For sources spread over several drives, the user can choose one
  archive folder instead: every batch's files go to `<chosen>/<group>/`. Files on the
  same drive as that folder are moved; files on another drive are copied, the copy is
  checked by size and data hash, and only then is the original removed.
- The card lists where each batch goes before the run, and reports each batch's result.
- A file already at the destination under that name is left in place and reported,
  never overwritten.
- `archive-source` takes `--files-from` and `--group` (the files and folder of one
  batch) and is run once per batch, like the pipeline. With neither it behaves as today.
- The delete action (verified against backup locations) is unchanged: it works per file
  already.

## Copy

Lead with the outcome. The Import card's empty state: "Add folders or files from every
card. Split them where you changed place, and each batch gets its own local time and
folder." The split action reads "Split before this file".

## Out of scope

- Several zones in one pipeline run, and assigning a zone from a file's date.
- Several profiles in one bucket. A bucket is one camera, as an import is today; files
  from another camera are caught by the existing `camera_mismatch` check.
- Saving batches between sessions. A card is imported once.

## Phases

1. Scripts: `--files-from` on `media-pipeline`. Tests: only the listed files are
   processed; a listed file outside `--source` is refused; a run without it is
   unchanged (existing suite).
2. Scripts: `--files-from` and `--group` on `archive-source`, in place on the card.
   Tests: a batch's files land in `<source>/<group>/` and the rest of the card is
   untouched; two batches give two folders side by side; a name collision leaves the
   file and reports it.
3. Scripts: archiving to one folder across drives. Tests: a copy is verified before
   the original is removed; a copy that fails the check leaves the original.
4. App: the bucket (add, drop, remove, counts) and the camera-order file list, with
   Quick Look and Remove from import.
5. App: batches (split, merge, selection), each batch's zone and group, and running
   the batches in turn, with the Files panel headed by batch.
6. App: Archive Source per batch, on the card or to one folder, with the per-batch
   preview.
