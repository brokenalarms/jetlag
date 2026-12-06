#!/bin/bash
# Install Gyroflow as an optional companion app, and report where it lives.
#
# Gyroflow ships as a full macOS .app. Its CLI (Contents/MacOS/gyroflow, which
# accepts --export-project for headless .gyroflow project generation) only runs
# from inside that bundle: extracted on its own it has an invalid code
# signature and is missing the mdk/Qt frameworks it links against. So the whole
# .app is installed, into
#
#     ~/Library/Application Support/Jetlag/tools/Gyroflow.app
#
# never inside Jetlag.app itself — writing into the signed bundle would break
# its signature.
#
# VERSION is both the version downloaded and the minimum accepted. Candidates
# are tried in this order; the first at or above VERSION wins, older ones are
# passed over (an existing install at or above VERSION is reported, never
# re-downloaded):
#   1. /Applications/Gyroflow.app
#   2. the Application Support tools directory above
#   3. gyroflow on $PATH
#   4. --configured PATH
#
# Usage: download-gyroflow.sh [--check] [--configured PATH]
#   --check   report presence only; never download or write anything
#
# JETLAG_GYROFLOW_DMG_URL replaces the release DMG URL (e.g. a file:// URL to a
# DMG the caller has already verified).
#
# Presence is reported on stdout as machine-readable data:
#   @@present=true|false
#   @@path=/resolved/path/to/gyroflow      (only when present)
#   @@source=applications|jetlag-tools|path|configured  (only when present)
#   @@version=X.Y.Z                         (only when present)
set -e

VERSION="1.7.1"
DMG_URL="${JETLAG_GYROFLOW_DMG_URL:-https://github.com/gyroflow/gyroflow/releases/download/v${VERSION}/Gyroflow-mac-universal.dmg}"

APPLICATIONS_DIR="${JETLAG_APPLICATIONS_DIR:-/Applications}"
TOOLS_DIR="${JETLAG_TOOLS_DIR:-$HOME/Library/Application Support/Jetlag/tools}"

CHECK_ONLY=false
CONFIGURED=""
while [ $# -gt 0 ]; do
    case "$1" in
        --check) CHECK_ONLY=true; shift ;;
        --configured) CONFIGURED="$2"; shift 2 ;;
        *) echo "Unknown argument: $1" >&2; exit 2 ;;
    esac
done

app_binary() {
    # Echo the CLI inside "$1/Gyroflow.app" when it is executable.
    local binary="$1/Gyroflow.app/Contents/MacOS/gyroflow"
    if [ -x "$binary" ]; then
        echo "$binary"
    fi
}

report_present() {
    echo "@@present=true"
    echo "@@path=$1"
    echo "@@source=$2"
    echo "@@version=$3"
}

binary_version() {
    # Echo X.Y.Z from the "Gyroflow v1.6.3" line of "$1 --version". Debug log
    # lines naming other versions (e.g. Qt's) can precede it on stdout.
    "$1" --version 2>/dev/null | grep -m 1 -oE '^Gyroflow v[0-9]+\.[0-9]+\.[0-9]+' | sed 's/^Gyroflow v//' || true
}

at_least_pinned() {
    [ -n "$1" ] && [ "$(printf '%s\n%s\n' "$VERSION" "$1" | sort -V | head -n 1)" = "$VERSION" ]
}

TOO_OLD=()

consider() {
    # Report "$1" as source "$2" when it is new enough; otherwise remember it.
    local binary="$1" source="$2" version
    [ -n "$binary" ] || return 1
    version="$(binary_version "$binary")"
    if at_least_pinned "$version"; then
        report_present "$binary" "$source" "$version"
        return 0
    fi
    TOO_OLD+=("$binary (${version:-unknown version})")
    return 1
}

resolve() {
    consider "$(app_binary "$APPLICATIONS_DIR")" applications && return 0
    consider "$(app_binary "$TOOLS_DIR")" jetlag-tools && return 0
    consider "$(command -v gyroflow || true)" path && return 0
    if [ -n "$CONFIGURED" ] && [ -x "$CONFIGURED" ]; then
        consider "$CONFIGURED" configured && return 0
    fi
    return 1
}

if resolve; then
    exit 0
fi

for old in "${TOO_OLD[@]}"; do
    echo "Gyroflow at $old is older than the minimum v${VERSION}" >&2
done

if [ "$CHECK_ONLY" = true ]; then
    echo "@@present=false"
    exit 0
fi

if [ "$(uname -s)" != "Darwin" ]; then
    echo "@@present=false"
    echo "Gyroflow is a macOS app and cannot be installed here" >&2
    exit 1
fi

TMPDIR_DL="$(mktemp -d)"
MOUNT="$TMPDIR_DL/mount"
trap 'hdiutil detach "$MOUNT" -quiet 2>/dev/null || true; rm -rf "$TMPDIR_DL"' EXIT

echo "Downloading Gyroflow v${VERSION}..." >&2
curl -fL --progress-bar -o "$TMPDIR_DL/Gyroflow.dmg" "$DMG_URL" >&2

echo "Mounting disk image..." >&2
mkdir -p "$MOUNT"
hdiutil attach "$TMPDIR_DL/Gyroflow.dmg" -mountpoint "$MOUNT" -nobrowse -quiet

if [ ! -d "$MOUNT/Gyroflow.app" ]; then
    echo "ERROR: no Gyroflow.app inside the downloaded disk image" >&2
    ls -la "$MOUNT" >&2
    echo "@@present=false"
    exit 1
fi

echo "Installing into $TOOLS_DIR..." >&2
mkdir -p "$TOOLS_DIR"
rm -rf "$TOOLS_DIR/Gyroflow.app"
cp -R "$MOUNT/Gyroflow.app" "$TOOLS_DIR/Gyroflow.app"

INSTALLED="$(app_binary "$TOOLS_DIR")"
if [ -z "$INSTALLED" ]; then
    echo "ERROR: installed Gyroflow.app has no runnable CLI" >&2
    echo "@@present=false"
    exit 1
fi

echo "Installed: $TOOLS_DIR/Gyroflow.app" >&2
report_present "$INSTALLED" jetlag-tools "$(binary_version "$INSTALLED")"
