#!/bin/bash
# Build, sign, notarize and staple the Jetlag that ships, as dist/Jetlag.dmg.
#
# Usage: release.sh --version X.Y.Z [--build N] [--identity NAME] [--notary-profile NAME]
#
#   --version         the version people see (MARKETING_VERSION), e.g. 1.0.0
#   --build           the build number (CURRENT_PROJECT_VERSION); defaults to the
#                     number of commits on HEAD, so every release counts up
#   --identity        the "Developer ID Application: …" certificate to sign with;
#                     needed only when the keychain holds more than one
#   --notary-profile  the notarytool keychain profile; defaults to
#                     $JETLAG_NOTARY_PROFILE, then "jetlag-notary"
#
# One-time setup and publishing are in docs/releasing.md.
#
# The app is signed here rather than by `xcodebuild -exportArchive`, because the
# export signs only the code it knows about: the scripts copied into
# Contents/Resources carry Mach-O files of their own (the vendored `tag` binary,
# PyYAML's compiled extension), and notarization rejects an app with any unsigned
# or non-hardened Mach-O inside it. So every Mach-O in the bundle is signed with
# the Developer ID, the hardened runtime and a secure timestamp, innermost first,
# then the app itself.
set -euo pipefail

ROOT=$(cd "$(dirname "$0")/../.." && pwd)
APP_NAME=Jetlag
ARCHIVED_APP="$ROOT/build/$APP_NAME.xcarchive/Products/Applications/$APP_NAME.app"
RELEASE_DIR="$ROOT/build/release"
APP="$RELEASE_DIR/$APP_NAME.app"
DMG_STAGING="$ROOT/build/dmg-staging"
DIST_DIR="$ROOT/dist"
DMG="$DIST_DIR/$APP_NAME.dmg"
ENTITLEMENTS="$ROOT/macos/Sources/App.entitlements"

die() { echo "error: $*" >&2; exit 1; }
step() { echo ""; echo "==> $*"; }

VERSION=""
BUILD=""
IDENTITY=""
NOTARY_PROFILE="${JETLAG_NOTARY_PROFILE:-jetlag-notary}"

while [ $# -gt 0 ]; do
  case "$1" in
    --version) VERSION="${2:-}"; shift 2 ;;
    --build) BUILD="${2:-}"; shift 2 ;;
    --identity) IDENTITY="${2:-}"; shift 2 ;;
    --notary-profile) NOTARY_PROFILE="${2:-}"; shift 2 ;;
    *) die "unknown argument: $1" ;;
  esac
done

[ -n "$VERSION" ] || die "pass the version people will see, e.g. make release VERSION=1.0.0"
[[ "$VERSION" =~ ^[0-9]+\.[0-9]+(\.[0-9]+)?$ ]] || die "version must look like 1.0 or 1.0.0, got '$VERSION'"
if [ -z "$BUILD" ]; then
  BUILD=$(git -C "$ROOT" rev-list --count HEAD 2>/dev/null) || die "no build number: pass --build N"
fi
[[ "$BUILD" =~ ^[0-9]+$ ]] || die "build number must be a whole number, got '$BUILD'"

for tool in make codesign xcrun hdiutil security ditto spctl; do
  command -v "$tool" >/dev/null 2>&1 || die "$tool not found: a release is built on a Mac with Xcode"
done

# Everything that can stop a release without spending a 10-minute archive on it
# is checked first: the certificate and the notary credentials.
step "Checking the signing certificate"
identities=$(security find-identity -v -p codesigning | sed -n 's/.*"\(Developer ID Application: [^"]*\)".*/\1/p' | sort -u)
if [ -n "$IDENTITY" ]; then
  printf '%s\n' "$identities" | grep -qxF "$IDENTITY" || die "'$IDENTITY' is not a valid Developer ID Application certificate in the keychain"
else
  count=$(printf '%s' "$identities" | grep -c . || true)
  [ "$count" -gt 0 ] || die "no Developer ID Application certificate in the keychain: see docs/releasing.md"
  [ "$count" -eq 1 ] || die "more than one Developer ID Application certificate; pick one with --identity:
$identities"
  IDENTITY="$identities"
fi
echo "Signing as: $IDENTITY"

step "Checking the notary credentials"
xcrun notarytool history --keychain-profile "$NOTARY_PROFILE" >/dev/null 2>&1 \
  || die "no notarytool keychain profile '$NOTARY_PROFILE': see docs/releasing.md"

step "Archiving $APP_NAME $VERSION ($BUILD)"
make -C "$ROOT" archive VERSION="$VERSION" BUILD_NUMBER="$BUILD"
[ -d "$ARCHIVED_APP" ] || die "the archive has no $APP_NAME.app at $ARCHIVED_APP"

rm -rf "$RELEASE_DIR"
mkdir -p "$RELEASE_DIR"
ditto "$ARCHIVED_APP" "$APP"

sign() {
  codesign --force --options runtime --timestamp --sign "$IDENTITY" "$@"
}

# Mach-O by its first four bytes: thin 32/64-bit in either byte order, and
# universal (fat) binaries.
is_macho() {
  case "$(od -An -tx1 -N4 "$1" 2>/dev/null | tr -d ' \n')" in
    feedface|cefaedfe|feedfacf|cffaedfe|cafebabe|bebafeca) return 0 ;;
    *) return 1 ;;
  esac
}

step "Signing the code inside the app"
main_exec="$APP/Contents/MacOS/$APP_NAME"
# Deepest paths first, so a nested bundle's own contents are signed before the
# bundle that holds them.
while IFS= read -r -d '' path; do
  if [ -d "$path" ]; then
    sign "$path"
  elif [ "$path" != "$main_exec" ] && is_macho "$path"; then
    # A loose binary inside a nested bundle is covered by that bundle's
    # signature, which is made after it here because the list is deepest-first.
    sign "$path"
  fi
done < <(find "$APP/Contents" \( \( -type d \( -name '*.framework' -o -name '*.bundle' -o -name '*.xpc' -o -name '*.app' -o -name '*.appex' \) \) -o -type f \) -print0 \
           | tr '\0' '\n' | awk '{ print gsub("/", "/") "\t" $0 }' | sort -rn | cut -f2- | tr '\n' '\0')

step "Signing $APP_NAME.app"
sign --entitlements "$ENTITLEMENTS" "$APP"
codesign --verify --deep --strict --verbose=2 "$APP"

step "Packaging $DMG"
rm -rf "$DMG_STAGING" "$DMG"
mkdir -p "$DIST_DIR" "$DMG_STAGING"
ditto "$APP" "$DMG_STAGING/$APP_NAME.app"
ln -s /Applications "$DMG_STAGING/Applications"
hdiutil create -volname "$APP_NAME" -srcfolder "$DMG_STAGING" -ov -format UDZO "$DMG"
rm -rf "$DMG_STAGING"
codesign --force --timestamp --sign "$IDENTITY" "$DMG"

step "Notarizing (this usually takes a few minutes)"
result=$(xcrun notarytool submit "$DMG" --keychain-profile "$NOTARY_PROFILE" --wait --output-format json)
echo "$result"
if ! printf '%s' "$result" | grep -Eq '"status" *: *"Accepted"'; then
  submission=$(printf '%s' "$result" | sed -n 's/.*"id" *: *"\([^"]*\)".*/\1/p' | head -1)
  if [ -n "$submission" ]; then
    echo "Apple's log for submission $submission:" >&2
    xcrun notarytool log "$submission" --keychain-profile "$NOTARY_PROFILE" >&2 || true
  fi
  die "notarization was not accepted; $DMG is signed but not notarized, so do not publish it"
fi

step "Stapling the notarization ticket"
xcrun stapler staple "$DMG"
xcrun stapler validate "$DMG"
spctl --assess --type open --context context:primary-signature --verbose "$DMG"

echo ""
echo "Release ready: $DMG ($APP_NAME $VERSION, build $BUILD)"
echo "To publish it on GitHub, where the website's Download button points:"
echo "  gh release create v$VERSION \"$DMG\" --title \"$APP_NAME $VERSION\" --notes \"…\""
