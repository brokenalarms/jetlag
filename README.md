# Jetlag

<div align=center>
  <img src="https://github.com/brokenalarms/jetlag/blob/main/macos/Sources/Assets.xcassets/AppIcon.appiconset/AppIcon.png" width=300>
</div>

A macOS app that takes footage from every camera on a trip from card to edit: it aligns every file so clips from all your cameras interleave in your video editor, files them the same way every time, and checks that every file is backed up before you wipe the card. See [docs/product-brief.md](docs/product-brief.md).

## Components

- **scripts/** — Python CLI tools for timestamp fixing, tagging, file organization, and gyroflow project generation. Work standalone with no knowledge of the app; `scripts/README.md` explains how to use them.
- **macos/** — SwiftUI app that reads `media-profiles.yaml`, edits camera profiles, and launches the scripts.
- **web/** — Marketing site (Vite + Tailwind).
