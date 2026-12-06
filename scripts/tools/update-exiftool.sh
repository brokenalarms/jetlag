#!/bin/bash
# Bump the vendored ExifTool (scripts/tools/exiftool + lib/) to the latest
# production release within its major version.
#
# The latest version is read only from the "most recent production release"
# line of exiftool.org/history.html; development releases listed above it are
# never taken. A production release in a different major is held back: a new
# major may change tags or behaviour the pipeline relies on, so it is reported
# (@@major_held) for a person to take on deliberately.
#
# Usage: update-exiftool.sh [--check]
#   --check   report versions only; never download or write anything
#
# Reported on stdout as machine-readable data:
#   @@pinned=<vendored version>
#   @@latest=<latest production version>
#   @@update_available=true|false
#   @@major_held=<latest>          (only when latest is in a different major)
#
# Without --check and with an update available, the tarball is downloaded,
# verified against the SHA2-256 line of exiftool.org/checksums.txt, and only
# then replaces exiftool, lib/ and the "Currently v<version>" line of README.
set -euo pipefail

TOOLS_DIR="${JETLAG_EXIFTOOL_TOOLS_DIR:-$(cd "$(dirname "$0")" && pwd)}"
HISTORY_URL="${JETLAG_EXIFTOOL_HISTORY_URL:-https://exiftool.org/history.html}"
CHECKSUMS_URL="${JETLAG_EXIFTOOL_CHECKSUMS_URL:-https://exiftool.org/checksums.txt}"
DOWNLOAD_BASE_URL="${JETLAG_EXIFTOOL_DOWNLOAD_BASE_URL:-https://downloads.sourceforge.net/project/exiftool}"

CHECK_ONLY=false
while [ $# -gt 0 ]; do
    case "$1" in
        --check) CHECK_ONLY=true; shift ;;
        *) echo "Unknown argument: $1" >&2; exit 2 ;;
    esac
done

fetch() {
    curl -fsSL --retry 3 "$@"
}

major() {
    echo "${1%%.*}"
}

minor() {
    echo "${1#*.}"
}

# True when $1 is a later version than $2 (both <major>.<minor>).
is_newer() {
    local a_major a_minor b_major b_minor
    a_major=$((10#$(major "$1"))); a_minor=$((10#$(minor "$1")))
    b_major=$((10#$(major "$2"))); b_minor=$((10#$(minor "$2")))
    [ "$a_major" -gt "$b_major" ] || { [ "$a_major" -eq "$b_major" ] && [ "$a_minor" -gt "$b_minor" ]; }
}

pinned="$("$TOOLS_DIR/exiftool" -ver)"
latest="$(fetch "$HISTORY_URL" \
    | grep 'most recent production release' \
    | sed -nE 's/.*Image-ExifTool-([0-9]+\.[0-9]+)\.tar\.gz.*/\1/p' \
    | head -n 1)"
if [ -z "$latest" ]; then
    echo "No production release found at $HISTORY_URL" >&2
    exit 1
fi

update_available=false
major_held=""
if [ "$(major "$latest")" != "$(major "$pinned")" ]; then
    major_held="$latest"
elif is_newer "$latest" "$pinned"; then
    update_available=true
fi

echo "@@pinned=$pinned"
echo "@@latest=$latest"
echo "@@update_available=$update_available"
if [ -n "$major_held" ]; then
    echo "@@major_held=$major_held"
fi

if [ "$CHECK_ONLY" = true ] || [ "$update_available" = false ]; then
    exit 0
fi

tarball_name="Image-ExifTool-${latest}.tar.gz"
work_dir="$(mktemp -d)"
trap 'rm -rf "$work_dir"' EXIT

fetch -o "$work_dir/$tarball_name" "$DOWNLOAD_BASE_URL/$tarball_name"

expected_sha="$(fetch "$CHECKSUMS_URL" \
    | sed -nE "s/^SHA2-256\(${tarball_name//./\\.}\)= *([0-9a-fA-F]{64}).*/\1/p" \
    | head -n 1)"
if [ -z "$expected_sha" ]; then
    echo "No SHA2-256 line for $tarball_name in $CHECKSUMS_URL" >&2
    exit 1
fi
actual_sha="$(shasum -a 256 "$work_dir/$tarball_name" | cut -d ' ' -f 1)"
if [ "$(echo "$expected_sha" | tr 'A-F' 'a-f')" != "$actual_sha" ]; then
    echo "Checksum mismatch for $tarball_name: expected $expected_sha, got $actual_sha" >&2
    exit 1
fi

tar -xzf "$work_dir/$tarball_name" -C "$work_dir"
release_dir="$work_dir/Image-ExifTool-${latest}"
if [ ! -x "$release_dir/exiftool" ] || [ ! -d "$release_dir/lib" ]; then
    echo "$tarball_name has no exiftool and lib/ at its top level" >&2
    exit 1
fi

rm -rf "$TOOLS_DIR/lib"
cp -R "$release_dir/lib" "$TOOLS_DIR/lib"
cp "$release_dir/exiftool" "$TOOLS_DIR/exiftool"
sed "s/Currently v${pinned//./\\.}/Currently v${latest}/" "$TOOLS_DIR/README" > "$work_dir/README"
cp "$work_dir/README" "$TOOLS_DIR/README"
