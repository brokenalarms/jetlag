# Product brief

Jetlag is a macOS app for people who film a trip on more than one camera. It takes
every card from import to safe to wipe, the same way every time. Copy, design and
features are judged against the three principles below, in this order.

## North stars

### 1. Sync: footage from every camera interleaves

Cameras keep their own clocks, and on a trip at least one of them is left in the wrong
time zone. Tell Jetlag the zone you were shooting in, and it aligns every file from
every camera so they appear interleaved in your video editor, in the order they were
shot.

The user states one thing they know (where they were); Jetlag works out the rest from
each file. They never correct a clip by hand or work out an offset.

### 2. Organize: your files are always where you expect them

Jetlag gives you an opinionated workflow, not a toolbox. Every import runs the same steps in
the same order and files media into the same folder structure. The value is
consistency: no import-by-import decisions, and a library that looks the same after
every trip.

That structure is one source library, the single source of truth for all source
footage: by camera, then year, trip and day (`Source Video/GoPro/2025/Japan/2025-10-05`).
Footage is never filed into a project. Every project imports from the library by
reference, so a clip shot for one edit is just as findable for the next, and any
project can point at the same source directory.

### 3. Verify: no guesswork before you wipe the card

Before a card is wiped, Jetlag checks that every file on it is backed up in each of the
locations the user requires, however many that is. A card is safe to wipe when, and
only when, every file is on every location. Nothing passes on a guess.

## Using the principles

- Lead with the outcome a principle promises, then the mechanism. "Clips from every
  camera interleave in your editor" comes before how timestamps are ranked.
- Each principle should be graspable at a glance, from a picture or a single line, not
  only from a paragraph.
- Detail that serves none of the three (an edge case, a metadata field) belongs in the
  docs, not the headline copy.
- A feature that serves none of the three needs a reason to exist.
