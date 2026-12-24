# Architecture

## Layout

```
/                         ← repo root
├── scripts/              ← Python/shell scripts (work standalone, no knowledge of app)
│   ├── *.py / *.sh       ← command lines: argument parsing and output only
│   ├── lib/              ← the logic, as ordinary importable modules
│   ├── media-profiles.yaml  ← shared config (scripts' own default; the app's shipped seed)
│   └── tests/            ← script test suite (belongs with the scripts)
├── macos/                ← macOS SwiftUI app (sibling to scripts/, not nested inside)
│   ├── Sources/          ← Swift source files
│   │   ├── Models/       ← AppState plus Pipeline/, Profiles/, Workflow/ state and value types
│   │   ├── Services/     ← Scripts/ (launching, processes, line reading), Profiles/ (profiles file I/O)
│   │   ├── Components/   ← reusable form controls; Results/ holds the Files panel and table
│   │   └── Views/        ← screens; AppKit/ holds the AppKit bridges they host
│   ├── Tests/            ← mirrors Sources/; Support/ holds the hosting helpers
│   └── project.yml       ← XcodeGen project spec
├── web/                  ← Vite + Tailwind marketing site
│   ├── src/page.js       ← SECTIONS list; renders and initialises the page
│   ├── src/content.js    ← product facts (price, URLs, free-file limit)
│   ├── src/sections/     ← each section is a standalone render function
│   ├── src/components/   ← shared pieces (section header, nav, timeline)
│   ├── tokens.js         ← Tailwind plugin: design/tokens.json → CSS variables
│   └── tests/            ← Vitest suite (`npm test`)
├── design/               ← shared design tokens, product facts (product.json), app icon generation, screenshots
└── docs/                 ← documentation
```

`scripts/`, `macos/`, and `web/` are independent components. `scripts/` and `macos/` share `media-profiles.yaml`. `web/` and `macos/` share color tokens via `design/tokens.json`, the free-file limit via `design/product.json`, which tests on both sides hold the app to, and the licence public key there too (`docs/licensing.md`). The scripts have no knowledge of the app or website.

At build time, the `Bundle scripts` build phase copies `scripts/` into `Contents/Resources/scripts/` inside the app bundle.

---

## System overview

Three components that share config:

1. **Python scripts** (`scripts/`) — CLI tools for timestamp fixing, tagging, organizing, gyroflow generation, run standalone or by the app; `scripts/README.md` is the user's guide. Each command is a `<command>.sh` at the top of `scripts/`, which `lib/launch.sh` runs as `cli/<command>.py`, a thin command line over the module named after it in `scripts/lib/` (`fix_media_timestamp`, `media_pipeline`, …); the pipeline and the tests import those modules directly. The pipeline itself is a package (`lib/media_pipeline/`): pre-flight checks over the whole batch, then each file through a list of stages run by one loop. See "Code layout" in `scripts/AGENTS.md`.
2. **Jetlag macOS app** (`macos/`) — SwiftUI wrapper that reads the same `media-profiles.yaml`, edits profiles, and launches the scripts.
3. **Marketing site** (`web/`) — static site sharing the design token palette with the macOS app.

---

## Profile system (`media-profiles.yaml`)

Profiles are a YAML mapping where the **dict key is the profile name** — there is no `name` field inside a profile block. Example:

```yaml
profiles:
  gopro:
    file_extensions: [.mp4]
    tags: [gopro, action]
    exif:
      make: GoPro
      model: HERO12 Black
```

This dict-key-as-name constraint is shared between the Swift model and the Python scripts. Neither side should add a `name` field inside the profile — the key is the name.

### A profile is a camera and a kind of media

A profile's identity is its `exif` camera (Make + Model) and its `type` (photo or video); the name is only a label. Both are read from media, never typed: a new profile starts from the source folder chosen for it, which `probe-camera` samples to report, per extension, the camera the files record and whether they are photos or video. That folder becomes the profile's source as chosen, and its ID defaults to camera + type. A camera therefore has at most one photo and one video profile; profiles that predate this and share a kind are flagged in the editor, not merged. Media that records no camera gets a profile named by hand, with no `exif`.

Nothing reads a source on its own: `probe-camera` runs only on the folder chosen for a new profile. The workflow's profile is picked by hand, as ever. The workflow reads its source once it is chosen (a profile picked, a folder browsed to, a typed path entered), never per keystroke or redraw, to learn whether its filenames carry timestamps. Every such read is a single walk that skips hidden entries and packages, so a Photos library inside a source is never opened.

`media-pipeline` checks every file against the profile's camera before processing (case-insensitively: cameras write `SONY`, profiles may say `Sony`). A dry run reports files from another camera as a `camera_mismatch` batch check and previews them; an apply refuses without `--allow-camera-mismatch`. `tag-media` only fills a Make/Model a file lacks — a camera-written value is never overwritten.

Every batch-level check is declared once in `CHECKS` (`scripts/lib/media_pipeline/preflight.py`): its token, its finder over the files' cached reads, its assent flag and which runs it refuses. One runner reports each finding as a `batch_check` event carrying `refused`, and stops the run once after every check has reported. The app keeps the last run's findings, asks about the refused ones in one alert, asks before an apply about every finding its preview reported, and passes the flags the user grants for that click; the token only picks the alert's text.

### Where the file lives

The live file the app reads and writes is `~/Library/Application Support/<app name>/media-profiles.yaml`, where `<app name>` is `Jetlag` for the installed app and `Jetlag Dev` for a suffixed worktree build (`ProfilesLocation.applicationSupportFolderName` derives it from the bundle name). It is created on first launch by copying `scripts/media-profiles.yaml` out of the app bundle, and is the user's from then on — a later launch never overwrites it.

The copy inside the bundle (`Contents/Resources/scripts/media-profiles.yaml`) is the shipped default and is only ever read. The `Bundle scripts` build phase replaces it on every build, so an edit written there would be discarded on the next build; an installed, signed app cannot write into its own bundle at all.

The location is not a setting. Settings shows the path read-only with Reveal in Finder; nothing about it is stored in preferences, so there is nothing to go stale. Unit tests run inside the app, so tests that read or write profiles through `AppState` hand it a `ProfilesLocation` in a temporary directory.

Standalone scripts resolve their own path (`scripts/lib/profiles.py`): `JETLAG_PROFILES_FILE` if set, otherwise `scripts/media-profiles.yaml` beside them. The app therefore exports `JETLAG_PROFILES_FILE` into every script it launches, so the pipeline reads the same file the app writes rather than the bundled default.

---

## User-facing strings (`Strings.swift`)

All user-facing text in the macOS app is centralized in `macos/Sources/Strings.swift` for i18n readiness. The file uses Apple's `String(localized:defaultValue:)` API, which integrates with String Catalogs (`.xcstrings`) when translations are added later.

**Structure** — strings are organized by feature area as nested enums:

| Enum | Scope |
|---|---|
| `Strings.Common` | Shared buttons/actions: Cancel, Delete, Browse |
| `Strings.Nav` | Sidebar tab labels |
| `Strings.Pipeline` | Pipeline step labels and help text |
| `Strings.Workflow` | Workflow view: labels, placeholders, toggles, warnings, help text |
| `Strings.Profiles` | Profile editor: labels, placeholders, dialog text, help text |
| `Strings.Verify` | Verify view: card, backup locations, options, verdict labels, summary |
| `Strings.Settings` | Settings view: sections, status, buttons |
| `Strings.Upgrade` | Upgrade dialog: titles, messages |
| `Strings.DiffTable` | Table column headers and status badges |
| `Strings.LogOutput` | Log output panel: title, buttons |
| `Strings.Errors` | Error messages from ProfileService, LicenseStore, ScriptRunner |

**Naming conventions:**
- Localization keys follow `section.element.type` format (e.g. `workflow.sourceDir.placeholder`)
- Static lets for fixed strings, static functions for interpolated strings (e.g. `Strings.DiffTable.fileCount(42)`)
- Labels: `fooLabel`, help text: `fooHelp`, placeholders: `fooPlaceholder`, buttons: `fooButton`

**Enum display names** — `PipelineStep` and `SidebarTab` expose a `.label` computed property that delegates to `Strings.Pipeline.*` / `Strings.Nav.*`. Views use `.label` for display instead of `.rawValue`.

**Rules:**
- All new user-facing strings must go in `Strings.swift` — no hardcoded strings in views or services
- Strings used in multiple views belong in `Strings.Common`
- Dynamic data (profile names, file paths, timezone identifiers) stays inline — only static text is centralized

---

## Metadata: one exiftool client

Every metadata read and write goes through `scripts/lib/exiftool.py`, the single exiftool client. It keeps one `exiftool -stay_open` process per script run and talks to it over stdin/stdout; scripts import its `exiftool` instance and never start exiftool themselves. It runs the exiftool on PATH — the vendored `scripts/tools/exiftool`, which the `.sh` wrappers put first — unless `JETLAG_EXIFTOOL` names another (tests use that to count calls).

It starts exiftool with `scripts/lib/data/exiftool-jetlag.config`, which declares jetlag's own XMP namespace (`XMP-jetlag`, `http://ns.jetlag.app/1.0/`). Exiftool refuses to write a tag it has no definition for, so a client started without the config silently drops every provenance write.

An exiftool write rebuilds a QuickTime file (`moov` moves ahead of `mdat`), so a copy jetlag has written never matches its card file byte for byte. `scripts/lib/footage.py` reads only the top-level box headers to find the footage — each `mdat` payload plus any trailer after the last box — which those writes leave unchanged; verify-card compares copies by its size and hash.

Every file the pipeline moves carries a provenance record — its card name in `XMP-xmpMM:PreservedFileName` and its clock fields as they were before jetlag's first write, in `XMP-jetlag` — written once and never overwritten. It rides in the file's single metadata write, fix-timestamp's (the step always runs; a missing record is reason enough for it to write), together with the tag step's camera fields. verify-card finds a renamed copy by that card name.

`verify-card` (`scripts/cli/verify_card.py`, logic in `scripts/lib/verify_card.py`) checks a card against backup locations before it is wiped. Like the other base scripts it knows nothing of profiles: it takes the source folder, each location as `--location NAME=ROOT`, and the extension lists as arguments, and writes JSONL events declared in `scripts/lib/verify-card-schema.yaml` (kept apart from the pipeline's schema). It is read-only. Copies are compared by total size or by data portion (`scripts/lib/data_portion.py`: the footage of a QuickTime video, the image items of a HEIF/AVIF still, a JPEG from start-of-scan, a TIFF-based raw file's full-size image strips, a RAF's raw block); a `host:/path` location is listed with `rsync --list-only` and never read. With `--verify-hashes` it also hashes each matched copy's data portion against the card's, on local locations (and network ones with `--include-network`, a `host:/path` copy hashed on its host over ssh), and records the hash in matching local copies (`XMP-jetlag:ContentSHA256`) so later runs need not read the card; `scripts/lib/volumes.py` labels each location local or network from the mount table. See `docs/specs/completed/verify-card.md`.

---

## Distribution

Direct distribution only via notarized DMG. No App Store version — the dependency on ExifTool and gyroflow (bundled CLI tools) makes sandboxing impractical, and direct distribution provides a simpler update path.

---

## Testing

Tests live in a `tests/` folder in each project (`scripts/tests/`, `macos/Tests/`).
Testing rules and the cost contracts are in `docs/testing.md`; per-platform commands are in `docs/environment.md`.
