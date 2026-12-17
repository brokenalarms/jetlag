# Import bucket and trip legs

## Goal

Today an import is one source folder, one zone and one group. A trip that crosses zones
has to be split by hand before Jetlag sees it: the user works out which clips were shot
where, drags them into one folder per zone, then imports each folder with its own
zone. That is the work north star 1 says the user never does. They should state where
they were, and Jetlag should work out which clips that covers.

This changes the Import step into a **bucket**: the user adds any mix of folders and
files, and Jetlag reads them and shows every clip on a timeline of the trip. The user
splits the trip into **legs**, each a zone with a start time, and sees straight away
which clips fall in which leg. One run then imports the whole bucket, with each file
taking the zone of its leg.

The **trip** (today's Organize "Group") becomes a single name, entered once at the top of
the workflow beside the profile, and used by Organize and by Archive Source: files land under `<year>/<trip>/<date>` and archived sources land
in a `<trip>` folder. The legs are saved with the trip, so the next
camera's import of the same trip starts with them already filled in and its clips
interleave with the first camera's.

## Why legs work

A camera clock keeps absolute time. When a camera is left on the wrong zone, the zone
label is wrong but the instant is still right (`completed/timestamp-source-of-truth.md`).
So each clip's instant places it on one timeline of the trip, whichever camera shot it
and whatever zone it was set to. A leg is a range of that timeline, and a clip belongs
to the leg its instant falls in. The user states their itinerary once ("Tokyo from
1 Oct, Seoul from 8 Oct 14:00") and never assigns a clip.

A camera that writes a naive clock (no zone, no UTC) knows its instant only up to its
own zone setting, so its position on the timeline may be off by the difference between
the set zone and the real one. That only matters for clips shot near a leg change; see
"Clips near a leg change".

## The bucket

The Import card holds a list of sources in place of the single source path.

- **Add** with a button (an open panel that accepts folders and files, multiple
  selection) or by dropping folders and files onto the card or the window.
- Each entry shows its name, path and number of media files for the profile's
  extensions. A folder is read recursively, as the source folder is today.
- An entry can be removed. Adding a file already covered by a folder in the bucket
  (or the same entry twice) adds nothing.
- The profile's saved `source_dir`, when it has one, is the first entry of a new
  session, so a fixed card reader path still works with no clicks.
- Files whose extension isn't the profile's are not added; the entry counts what was
  left out ("3 files not for this profile").

As today, adding sources replaces nothing on disk, and nothing is read until a source is
added (never per keystroke or redraw), in a single walk that skips hidden entries and
packages.

## The preview

Adding a source starts a read of its files. Results stream in, so the timeline fills as
files are read; a 400-file card should show its first clips within a second.

The read reports one record per file:

| Field | Value |
|---|---|
| `path` | the file |
| `instant` | its best timestamp as an instant (`get_best_timestamp()`, the same ranking the correction uses) |
| `certain` | whether the instant is a UTC-specified clock or a zoned field (true), or a naive clock read in the camera's own setting (false) |
| `zone` | the zone the file records, if it records one |
| `camera` | Make and Model |

This is a read only: it costs one exiftool read per file through the shared client,
and the reads are kept for the run so a dry run straight after does not read again if
the files are unchanged (size and modification time).

### The timeline

```
 Trip  [ Japan & Korea 2025        ]

 ┌ Legs ──────────────────────────────────────────────────────────────────┐
 │  ● Tokyo   +09:00   from the start            212 clips                │
 │  ● Seoul   +09:00   from 8 Oct 14:00          163 clips      ✕          │
 │  ● Bangkok +07:00   from 15 Oct 09:30          73 clips      ✕          │
 │  + Add leg                                                             │
 └────────────────────────────────────────────────────────────────────────┘

   1 Oct      3        5        7   │ 9       11       13      15│  17
   ▮▮ ▮▮▮▮  ▮▮▮  ▮▮▮▮▮  ▮▮  ▮▮▮▮    │ ▮▮▮  ▮▮▮▮  ▮▮▮▮  ▮▮▮▮      │ ▮▮▮ ▮▮
   └──────────── Tokyo ─────────────┘└──────── Seoul ───────────┘└ Bangkok
                                    ↑ 2 clips near this change
```

- One horizontal timeline from the first clip to the last, in days. Each clip is a
  tick; dense stretches become bars. A long trip scrolls horizontally.
- Each leg is a coloured band under the ticks, labelled with its place. The ticks take
  their leg's colour, so a misplaced boundary is visible as a run of the wrong colour.
- A boundary is dragged along the timeline to move it, or typed exactly in the leg
  list. Dragging snaps to gaps between clips; the gap itself is the moment of travel,
  so a boundary anywhere inside it assigns the same clips.
- **Add leg** splits the leg at the end of the timeline, or, from the timeline's
  context menu, at the gap under the pointer. Gaps longer than a night (16 hours or
  more) that don't have a boundary are marked faintly as likely travel, with "Split
  here", since that is where a leg usually changes; a leg is never added unasked.
- A leg's zone is picked with the existing timezone picker. Two neighbouring legs may
  share a zone (Tokyo then Seoul, both +09:00); they still name different places.
- Selecting a leg lists its clips beneath the timeline, grouped by day, with the
  time each will be labelled with once corrected. Clicking a tick selects that clip in
  the list.

### Pre-filling legs

- A trip that already has legs (an earlier import of another camera) uses them.
- Otherwise, if any clips record their own zone (phones and some cameras do), the
  first leg is that zone, and a change of recorded zone between consecutive clips
  proposes a boundary at the gap between them. These are proposals: they show as
  dashed until the user accepts or edits the leg.
- Otherwise there is one leg with no zone, and the step is not ready until it has one,
  as today.

### Clips near a leg change

A clip whose instant isn't `certain` could sit up to the difference between the two
legs' offsets either side of where it is drawn. When that window crosses a boundary,
the clip is marked under the boundary ("2 clips near this change") and listed with both
labels it could take. The user resolves it by moving the boundary, never by editing the
clip; if they leave it, the clip takes the leg it is drawn in. Neighbouring legs with the
same offset have no such window.

## The run

One pipeline run imports the whole bucket.

- `media-pipeline` takes `--source` repeatably (folders or files). The run's files are
  every media file under all of them, de-duplicated by resolved path. With one
  `--source` folder it behaves exactly as today.
- `media-pipeline` takes a leg list in place of a single `--timezone`:
  `--leg START=ZONE`, repeatable, where `START` is an ISO 8601 instant with offset
  and the first leg's `START` may be `-`(from the start). Each file's zone is the leg
  its instant falls in. `--timezone ZONE` stays, as one leg from the start; the two
  can't be combined. Zone names resolve per file as they do today, so DST inside a leg
  still works.
- Every `timestamp_result` carries `leg` (its index), so the Files panel can group
  or colour rows by leg.
- `mixed_timezones` compares files within a leg, not across the batch: two legs in
  different zones are the point, not a finding. `zone_relabel` compares each file with
  its own leg's zone.
- `--group` is unchanged, and the app passes the trip name to it.

The scripts stay standalone: `--leg` and repeated `--source` are plain arguments, and the
read that feeds the preview is a script command (`scan-source --clips`, one JSONL record
per file), so the whole flow can be driven from a shell.

## Archive Source

Today the step renames the one source folder in place, or moves it to a chosen
destination. With a bucket there may be several folders and some loose files.

- The destination defaults to **beside each source**, as today's in-place archive
  does, because archiving is a move and a source can only move on its own drive. A
  chosen destination applies to every source; a source on another drive is left where
  it is and reported.
- The Archive card gains a **Trip folder** toggle, on by default whenever a trip is
  named, showing the trip name. With it on, each source goes under `<destination>/<trip>/`;
  off, under `<destination>/` as today.
- The card lists where each source will go, so the result is visible before the run.
- Each folder in the bucket is archived as a folder, under its own name with the
  "copied <date>" suffix if rename is on.
- Loose files are moved into the archive folder directly, keeping their names. A file
  already there with that name is left in place and reported, never overwritten.
- `archive-source` takes the same repeated `--source` and a `--group`, and reports one
  result per source.
- The delete action (verified against backup locations) is unchanged: it works per
  file already.

## Where it is saved

Legs are saved per trip in the profiles file, in a top-level `trips:` mapping keyed by
the trip name, like `backups:` and `verify:`:

```yaml
trips:
  Japan & Korea 2025:
    legs:
      - { zone: Asia/Tokyo }
      - { zone: Asia/Seoul, start: "2025-10-08T14:00:00+09:00" }
      - { zone: Asia/Bangkok, start: "2025-10-15T09:30:00+07:00" }
```

The Trip field suggests recent trip names as the user types. Picking an existing trip
loads its legs; editing them in an import saves them back when the import is applied
(not on a dry run), so a preview never changes the record. The scripts ignore `trips:`;
only the app reads it.

## Copy

Lead with the outcome. The Import card's empty state: "Add folders or files from every
card. Tell Jetlag where you were, and each clip gets the right local time." The leg list
heading is "Where you were", not "Timezones".

## Out of scope

- Several profiles in one bucket. A bucket is one camera, as an import is today;
  files from another camera are caught by the existing `camera_mismatch` check. A later
  spec can route files to profiles by `probe-camera`.
- Correcting a camera clock that was wrong in absolute time (not just in zone). That
  stays `--time-offset`, applied to the whole run.
- Editing a single clip's zone. If a clip is in the wrong leg, the boundary is wrong.

## Phases

1. Scripts: repeated `--source` on `media-pipeline` and `archive-source`. Tests: files
   from two folders and a loose file are all imported once; a file inside a listed
   folder and listed again is imported once; one `--source` folder runs exactly as
   before (existing suite unchanged).
2. Scripts: `--leg`, `leg` in `timestamp_result`, per-leg `mixed_timezones` and
   `zone_relabel`. Tests: files either side of a boundary get their legs' zones; a
   file exactly at a boundary takes the later leg; `--timezone` alone equals a single
   `--leg -=ZONE`; two legs in different zones raise no `mixed_timezones`; the
   metadata call contract is unchanged.
3. Scripts: `scan-source --clips`. Tests: each record's instant equals the instant the
   correction uses for that file; `certain` is false only for a naive clock; one
   exiftool read per file.
4. Archive: `--group` and per-source results. Tests: two folders and a loose file land
   under `<destination>/<group>/`; a name collision leaves the file and reports it.
5. App: the bucket on the Import card (add, drop, remove, counts), passing repeated
   `--source`.
6. App: the timeline, the leg list, `trips:` in the profiles file, and the trip name
   shared by Organize and Archive.
7. App: proposed legs from recorded zones, likely-travel gaps, and clips near a leg
   change.
