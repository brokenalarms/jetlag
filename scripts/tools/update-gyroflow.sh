#!/bin/bash
# Raise the Gyroflow version download-gyroflow.sh pins (its VERSION line) to
# the latest stable release within the same major version.
#
# The candidate is the highest release of gyroflow/gyroflow that is neither a
# draft nor a prerelease and whose major matches VERSION's. A newer release in
# a higher major is held back: it may change the --export-project CLI or the
# .gyroflow format the pipeline relies on, so it is reported (@@major_held) for
# a person to take on deliberately.
#
# Usage: update-gyroflow.sh [--check]
#   --check   report versions only; never rewrite download-gyroflow.sh
#
# Reported on stdout as machine-readable data:
#   @@pinned=<VERSION in download-gyroflow.sh>
#   @@candidate=<highest stable release in the pinned major>
#   @@update_available=true|false
#   @@dmg_url=<candidate's Gyroflow-mac-universal.dmg>   (only when update_available)
#   @@dmg_sha256=<that asset's sha256 digest, hex>       (only when update_available)
#   @@major_held=<highest release in a higher major>     (only when one exists)
#
# Without --check and with an update available, VERSION is rewritten to the
# candidate. The DMG is not downloaded here; the caller verifies it against
# @@dmg_sha256 before installing.
set -euo pipefail

DOWNLOAD_GYROFLOW="${JETLAG_DOWNLOAD_GYROFLOW:-$(cd "$(dirname "$0")" && pwd)/download-gyroflow.sh}"
DMG_NAME="Gyroflow-mac-universal.dmg"

CHECK_ONLY=false
while [ $# -gt 0 ]; do
    case "$1" in
        --check) CHECK_ONLY=true; shift ;;
        *) echo "Unknown argument: $1" >&2; exit 2 ;;
    esac
done

releases_json() {
    if [ -n "${JETLAG_GYROFLOW_RELEASES_FILE:-}" ]; then
        cat "$JETLAG_GYROFLOW_RELEASES_FILE"
    else
        gh api --paginate repos/gyroflow/gyroflow/releases
    fi
}

highest() {
    sort -V | tail -n 1
}

pinned="$(sed -nE 's/^VERSION="(.*)"$/\1/p' "$DOWNLOAD_GYROFLOW")"
if [ -z "$pinned" ]; then
    echo "No VERSION=\"...\" line in $DOWNLOAD_GYROFLOW" >&2
    exit 1
fi
pinned_major="${pinned%%.*}"

# `gh api --paginate` prints one JSON array per page; -s gathers them.
releases="$(releases_json | jq -s 'add | map(select((.draft | not) and (.prerelease | not)))')"
stable_versions="$(echo "$releases" | jq -r '.[].tag_name | ltrimstr("v")')"

candidate="$(echo "$stable_versions" | awk -F. -v major="$pinned_major" '$1 == major' | highest)"
if [ -z "$candidate" ]; then
    echo "No stable Gyroflow release in major $pinned_major" >&2
    exit 1
fi
major_held="$(echo "$stable_versions" | awk -F. -v major="$pinned_major" '$1 + 0 > major + 0' | highest)"

update_available=false
if [ "$candidate" != "$pinned" ] && [ "$(printf '%s\n%s\n' "$pinned" "$candidate" | highest)" = "$candidate" ]; then
    update_available=true
fi

echo "@@pinned=$pinned"
echo "@@candidate=$candidate"
echo "@@update_available=$update_available"
if [ "$update_available" = true ]; then
    asset="$(echo "$releases" | jq -c --arg tag "v$candidate" --arg name "$DMG_NAME" \
        'first(.[] | select(.tag_name == $tag)) | .assets[] | select(.name == $name)')"
    if [ -z "$asset" ]; then
        echo "Gyroflow v$candidate has no $DMG_NAME asset" >&2
        exit 1
    fi
    echo "@@dmg_url=$(echo "$asset" | jq -r '.browser_download_url')"
    echo "@@dmg_sha256=$(echo "$asset" | jq -r '.digest // "" | ltrimstr("sha256:")')"
fi
if [ -n "$major_held" ]; then
    echo "@@major_held=$major_held"
fi

if [ "$CHECK_ONLY" = true ] || [ "$update_available" = false ]; then
    exit 0
fi

rewritten="$(mktemp)"
trap 'rm -f "$rewritten"' EXIT
sed "s/^VERSION=\"${pinned//./\\.}\"\$/VERSION=\"$candidate\"/" "$DOWNLOAD_GYROFLOW" > "$rewritten"
cat "$rewritten" > "$DOWNLOAD_GYROFLOW"
