"""release.sh against stand-in Apple tools.

`make release` is the one path from the repository to a DMG people can download
and open without Gatekeeper refusing it. It can only really run on a Mac with a
Developer ID certificate and notary credentials, so these tests put stand-ins for
make, codesign, security, xcrun, hdiutil, ditto and spctl first on PATH. Each
stand-in records its call, and make builds a fake archive shaped like the real
one: a main executable, a framework, the vendored `tag` binary and a compiled
Python extension among the bundled scripts, and plain scripts that are not code.

What the tests hold the script to, and why it matters:
- every Mach-O inside the app is signed with the hardened runtime and a secure
  timestamp before the app itself, because notarization rejects an app with any
  unsigned or non-hardened binary inside it, and signing the app first would
  leave its seal over contents that then change;
- the DMG that is notarized is the signed one, and it is stapled only once Apple
  accepts it, so a rejected build is never left looking publishable;
- a missing certificate or notary profile stops the run before the archive,
  which is the slow step.
"""

import os
import shutil
import stat
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SCRIPT = REPO / "macos" / "BuildScripts" / "release.sh"
ENTITLEMENTS = REPO / "macos" / "Sources" / "App.entitlements"

DEV_ID = "Developer ID Application: Test Person (TEAM123456)"
OTHER_DEV_ID = "Developer ID Application: Other Person (TEAM654321)"
APPLE_DEV = "Apple Development: Test Person (DEVTEAM000)"

MACHO_64 = bytes.fromhex("cffaedfe") + b"\0" * 60
MACHO_FAT = bytes.fromhex("cafebabe") + b"\0" * 60

# One line per call: the tool's name, then its arguments, tab-separated.
RECORD = 'printf "%s" "$(basename "$0")" >> "$STUB_LOG"; for a in "$@"; do printf "\\t%s" "$a" >> "$STUB_LOG"; done; echo >> "$STUB_LOG"\n'

STUBS = {
    # make -C ROOT archive VERSION=… BUILD_NUMBER=…: lay out the archive the
    # real build produces, with code and non-code files among the resources.
    "make": RECORD + textwrap.dedent("""\
        root="$2"
        app="$root/build/Jetlag.xcarchive/Products/Applications/Jetlag.app/Contents"
        mkdir -p "$app/MacOS" "$app/Frameworks/Yams.framework/Versions/A" \\
                 "$app/Resources/scripts/tools" "$app/Resources/scripts/site-packages/yaml"
        cp "$STUB_MACHO_64" "$app/MacOS/Jetlag"
        cp "$STUB_MACHO_64" "$app/Frameworks/Yams.framework/Versions/A/Yams"
        cp "$STUB_MACHO_64" "$app/Resources/scripts/tools/tag"
        cp "$STUB_MACHO_FAT" "$app/Resources/scripts/site-packages/yaml/_yaml.cpython-39-darwin.so"
        printf '#!/usr/bin/perl\\nprint 1;\\n' > "$app/Resources/scripts/tools/exiftool"
        printf '#!/bin/bash\\necho hi\\n' > "$app/Resources/scripts/media-pipeline.sh"
        """),
    "codesign": RECORD,
    "ditto": RECORD + 'cp -R "$1" "$2"\n',
    # The last argument is the DMG; write what the staging folder held into it,
    # so a test can see what the image was made from.
    "hdiutil": RECORD + textwrap.dedent("""\
        src=""; prev=""
        for a in "$@"; do [ "$prev" = "-srcfolder" ] && src="$a"; prev="$a"; out="$a"; done
        ls -A "$src" > "$out"
        """),
    "security": RECORD + textwrap.dedent("""\
        n=1
        printf '%s\\n' "$STUB_IDENTITIES" | while IFS= read -r id; do
          [ -n "$id" ] && echo "  $n) 0123456789ABCDEF \\"$id\\"" && n=$((n+1))
        done
        echo "     N valid identities found"
        """),
    "xcrun": RECORD + textwrap.dedent("""\
        case "$1 $2" in
          "notarytool history") exit "${STUB_HISTORY_EXIT:-0}" ;;
          "notarytool submit") printf '%s\\n' "$STUB_NOTARY_RESULT" ;;
          "notarytool log") echo '{"issues": []}' ;;
        esac
        """),
    "spctl": RECORD,
}

ACCEPTED = '{"id": "sub-111", "message": "Processing complete", "status": "Accepted"}'
INVALID = '{"id": "sub-222", "message": "Processing complete", "status": "Invalid"}'


class ReleaseScriptTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="jetlag-release-test-"))
        self.addCleanup(shutil.rmtree, self.tmp)
        self.root = self.tmp / "repo"
        (self.root / "macos" / "BuildScripts").mkdir(parents=True)
        (self.root / "macos" / "Sources").mkdir(parents=True)
        shutil.copy(SCRIPT, self.root / "macos" / "BuildScripts" / "release.sh")
        shutil.copy(ENTITLEMENTS, self.root / "macos" / "Sources" / "App.entitlements")

        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        for name, body in STUBS.items():
            path = self.bin / name
            path.write_text("#!/bin/bash\n" + body)
            path.chmod(path.stat().st_mode | stat.S_IXUSR)
        (self.tmp / "macho64").write_bytes(MACHO_64)
        (self.tmp / "machofat").write_bytes(MACHO_FAT)
        self.log = self.tmp / "calls.log"

        self.app = self.root / "build" / "release" / "Jetlag.app"
        self.dmg = self.root / "dist" / "Jetlag.dmg"

    def run_release(self, *args, identities=(DEV_ID,), history_exit=0, notary=ACCEPTED):
        env = dict(os.environ)
        env.update(
            PATH=f"{self.bin}:{env['PATH']}",
            STUB_LOG=str(self.log),
            STUB_MACHO_64=str(self.tmp / "macho64"),
            STUB_MACHO_FAT=str(self.tmp / "machofat"),
            STUB_IDENTITIES="\n".join(identities),
            STUB_HISTORY_EXIT=str(history_exit),
            STUB_NOTARY_RESULT=notary,
        )
        env.pop("JETLAG_NOTARY_PROFILE", None)
        script = self.root / "macos" / "BuildScripts" / "release.sh"
        return subprocess.run(
            ["bash", str(script), *args],
            env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL,
        )

    def calls(self, tool=None):
        if not self.log.exists():
            return []
        rows = [line.split("\t") for line in self.log.read_text().splitlines()]
        return [r for r in rows if tool is None or r[0] == tool]

    def signings(self):
        """Every codesign call that signs something, as (target, args), in order."""
        return [(c[-1], c[1:-1]) for c in self.calls("codesign") if "--verify" not in c]

    def call_index(self, predicate):
        for i, c in enumerate(self.calls()):
            if predicate(c):
                return i
        self.fail("expected call not made; calls were:\n" + "\n".join(" ".join(c) for c in self.calls()))

    # -- a release that goes through -------------------------------------------

    def test_every_binary_inside_the_app_is_signed_hardened_before_the_app(self):
        # Notarization rejects an app holding an unsigned or non-hardened Mach-O,
        # and the scripts bundled into Resources bring two of them (tag and
        # PyYAML's extension) that Xcode's export does not sign.
        result = self.run_release("--version", "1.2.0", "--build", "7")
        self.assertEqual(result.returncode, 0, result.stderr)

        contents = self.app / "Contents"
        expected_nested = {
            str(contents / "Resources/scripts/tools/tag"),
            str(contents / "Resources/scripts/site-packages/yaml/_yaml.cpython-39-darwin.so"),
            str(contents / "Frameworks/Yams.framework/Versions/A/Yams"),
            str(contents / "Frameworks/Yams.framework"),
        }
        signed = self.signings()
        targets = [t for t, _ in signed]
        app_at = targets.index(str(self.app))
        self.assertEqual(set(targets[:app_at]), expected_nested,
                         "expected exactly the nested code signed before the app")

        for target, args in signed[: app_at + 1]:
            self.assertIn("--options", args, target)
            self.assertEqual(args[args.index("--options") + 1], "runtime", target)
            self.assertIn("--timestamp", args, target)
            self.assertEqual(args[args.index("--sign") + 1], DEV_ID, target)

        # Plain scripts are not code and the main executable is sealed by the
        # app's own signature, so none of them is signed on its own.
        for not_code in ("Resources/scripts/tools/exiftool", "Resources/scripts/media-pipeline.sh", "MacOS/Jetlag"):
            self.assertNotIn(str(contents / not_code), targets)

        # A framework's binary is signed before the framework that seals it.
        self.assertLess(targets.index(str(contents / "Frameworks/Yams.framework/Versions/A/Yams")),
                        targets.index(str(contents / "Frameworks/Yams.framework")))

        app_args = signed[app_at][1]
        self.assertEqual(app_args[app_args.index("--entitlements") + 1],
                         str(self.root / "macos/Sources/App.entitlements"))

    def test_the_archive_carries_the_version_and_build_number(self):
        result = self.run_release("--version", "1.2.0", "--build", "7")
        self.assertEqual(result.returncode, 0, result.stderr)
        make = self.calls("make")
        self.assertEqual(len(make), 1)
        self.assertEqual(make[0][1:], ["-C", str(self.root), "archive", "VERSION=1.2.0", "BUILD_NUMBER=7"])

    def test_the_signed_dmg_is_notarized_then_stapled(self):
        result = self.run_release("--version", "1.2.0", "--build", "7")
        self.assertEqual(result.returncode, 0, result.stderr)

        # The image holds the signed app and the Applications shortcut.
        self.assertEqual(sorted(self.dmg.read_text().split()), ["Applications", "Jetlag.app"])

        dmg = str(self.dmg)
        app_signed = self.call_index(lambda c: c[0] == "codesign" and c[-1] == str(self.app) and "--verify" not in c)
        image_made = self.call_index(lambda c: c[0] == "hdiutil" and c[-1] == dmg)
        dmg_signed = self.call_index(lambda c: c[0] == "codesign" and c[-1] == dmg)
        submitted = self.call_index(lambda c: c[:3] == ["xcrun", "notarytool", "submit"] and c[3] == dmg)
        stapled = self.call_index(lambda c: c[:3] == ["xcrun", "stapler", "staple"] and c[-1] == dmg)
        self.assertLess(app_signed, image_made)
        self.assertLess(image_made, dmg_signed)
        self.assertLess(dmg_signed, submitted)
        self.assertLess(submitted, stapled)

        submit = self.calls()[submitted]
        self.assertEqual(submit[submit.index("--keychain-profile") + 1], "jetlag-notary")
        self.assertIn("--wait", submit)

    def test_one_of_two_certificates_is_chosen_with_identity(self):
        result = self.run_release("--version", "1.0", "--build", "1", "--identity", OTHER_DEV_ID,
                                  identities=(DEV_ID, OTHER_DEV_ID))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual({args[args.index("--sign") + 1] for _, args in self.signings()}, {OTHER_DEV_ID})

    # -- releases that must stop -----------------------------------------------

    def assert_stopped_before_archiving(self, result):
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.calls("make"), [], "the archive should not have started")
        self.assertEqual(self.signings(), [])
        self.assertFalse(self.dmg.exists())

    def test_no_developer_id_stops_before_archiving(self):
        # A development certificate signs builds that only run on the
        # developer's own Macs; Apple will not notarize them.
        self.assert_stopped_before_archiving(
            self.run_release("--version", "1.0.0", "--build", "1", identities=(APPLE_DEV,)))

    def test_two_developer_ids_without_a_choice_stop_before_archiving(self):
        self.assert_stopped_before_archiving(
            self.run_release("--version", "1.0.0", "--build", "1", identities=(DEV_ID, OTHER_DEV_ID)))

    def test_a_missing_notary_profile_stops_before_archiving(self):
        self.assert_stopped_before_archiving(
            self.run_release("--version", "1.0.0", "--build", "1", history_exit=1))

    def test_a_missing_or_malformed_version_stops_before_archiving(self):
        self.assert_stopped_before_archiving(self.run_release("--build", "1"))
        self.assert_stopped_before_archiving(self.run_release("--version", "v1", "--build", "1"))

    def test_a_rejected_notarization_is_not_stapled(self):
        # The DMG on disk is signed but not notarized; stapling or reporting it
        # ready would make it look publishable when Gatekeeper would refuse it.
        result = self.run_release("--version", "1.0.0", "--build", "1", notary=INVALID)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual([c for c in self.calls("xcrun") if c[1] == "stapler"], [])
        self.assertIn(["xcrun", "notarytool", "log", "sub-222", "--keychain-profile", "jetlag-notary"],
                      self.calls("xcrun"))


class MakefileVersionFlagsTests(unittest.TestCase):
    """`make archive VERSION=… BUILD_NUMBER=…` must reach xcodebuild, or every
    release would ship as project.yml's 0.1.0 (1) and updates could not tell
    one build from the next. Checked with make's dry run, which prints the
    commands without running xcodegen or xcodebuild."""

    def dry_run(self, *variables):
        if shutil.which("make") is None:
            self.skipTest("make not installed")
        result = subprocess.run(["make", "-n", "-C", str(REPO), "archive", *variables],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_version_and_build_number_reach_xcodebuild(self):
        out = self.dry_run("VERSION=1.2.0", "BUILD_NUMBER=7")
        self.assertIn("MARKETING_VERSION=1.2.0", out)
        self.assertIn("CURRENT_PROJECT_VERSION=7", out)

    def test_without_them_the_project_version_is_kept(self):
        out = self.dry_run()
        self.assertNotIn("MARKETING_VERSION=", out)
        self.assertNotIn("CURRENT_PROJECT_VERSION=", out)


if __name__ == "__main__":
    unittest.main()
