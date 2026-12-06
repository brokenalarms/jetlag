#!/usr/bin/env python3
"""
Test suite for generate-gyroflow

Run with: pytest scripts/tests/commands/test_generate_gyroflow.py -v
"""

import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Optional

import pytest
import yaml

from helpers.media import create_motion_video, create_test_video
from helpers import SCRIPT_DIR
from lib import generate_gyroflow

GENERATE_GYROFLOW = SCRIPT_DIR / "generate-gyroflow.sh"
PROFILES_FILE = SCRIPT_DIR / "media-profiles.yaml"
DOWNLOAD_GYROFLOW = SCRIPT_DIR / "tools" / "download-gyroflow.sh"


def run_generate_gyroflow(args: list[str]) -> subprocess.CompletedProcess:
    """Run generate-gyroflow.sh with given args."""
    quoted_args = " ".join(shlex.quote(arg) for arg in args)
    cmd = f"{GENERATE_GYROFLOW} {quoted_args}"
    return subprocess.run(
        cmd,
        shell=True,
        executable="/bin/bash",
        capture_output=True,
        text=True,
        cwd=SCRIPT_DIR,
    )


def pinned_gyroflow_version() -> str:
    """The VERSION download-gyroflow.sh downloads and accepts as a minimum."""
    match = re.search(r'^VERSION="([0-9.]+)"$', DOWNLOAD_GYROFLOW.read_text(), re.MULTILINE)
    assert match, "download-gyroflow.sh declares no VERSION"
    return match.group(1)


PINNED_VERSION = pinned_gyroflow_version()
NEWER_VERSION = f"{int(PINNED_VERSION.split('.')[0]) + 1}.0.0"
OLDER_VERSION = "0.0.1"


def make_gyroflow_binary(binary: Path, version: str = NEWER_VERSION) -> Path:
    """A stand-in gyroflow CLI that answers --version like the real one."""
    binary.parent.mkdir(parents=True, exist_ok=True)
    binary.write_text(f'#!/bin/bash\necho "Gyroflow v{version}"\n')
    binary.chmod(0o755)
    return binary


def make_gyroflow_app(root: Path, version: str = NEWER_VERSION) -> Path:
    """A stand-in Gyroflow.app under root; returns its CLI binary."""
    return make_gyroflow_binary(root / "Gyroflow.app" / "Contents" / "MacOS" / "gyroflow", version)


def get_test_preset() -> str:
    """Get a test preset JSON string."""
    return json.dumps({"stabilization": {"max_zoom": 105.0}})


class TestNoMotionData:
    """Tests for videos without motion/gyro data streams."""

    def test_no_motion_data_skipped(self):
        """A plain video without motion data should be skipped."""
        with tempfile.TemporaryDirectory() as tmpdir:
            video = Path(tmpdir) / "test.mp4"
            create_test_video(video)

            run_generate_gyroflow([
                str(video), "--preset", get_test_preset(), "--apply"
            ])

            gyroflow_file = video.with_suffix(".gyroflow")
            assert not gyroflow_file.exists(), ".gyroflow should not be created for video without motion data"

    def test_no_motion_data_reports_skipped(self):
        """Skip message should include path and reason."""
        with tempfile.TemporaryDirectory() as tmpdir:
            video = Path(tmpdir) / "test.mp4"
            create_test_video(video)

            result = run_generate_gyroflow([
                str(video), "--preset", get_test_preset(), "--apply"
            ])

            assert "no motion data" in result.stderr.lower()
            assert "@@action=skipped" in result.stdout

    def test_no_motion_data_exits_zero(self):
        """Skipping a file without motion data is not an error."""
        with tempfile.TemporaryDirectory() as tmpdir:
            video = Path(tmpdir) / "test.mp4"
            create_test_video(video)

            result = run_generate_gyroflow([
                str(video), "--preset", get_test_preset(), "--apply"
            ])

            assert result.returncode == 0

    def test_no_motion_data_skipped_in_dry_run(self):
        """Motion data check runs before dry run — skips without mentioning dry run."""
        with tempfile.TemporaryDirectory() as tmpdir:
            video = Path(tmpdir) / "test.mp4"
            create_test_video(video)

            result = run_generate_gyroflow([
                str(video), "--preset", get_test_preset()
            ])

            assert "no motion data" in result.stderr.lower()
            assert "@@action=skipped" in result.stdout


class TestDryRun:
    """Tests for dry run mode (no --apply)."""

    def test_dry_run_no_file_created(self):
        """Dry run should not create a .gyroflow file even if motion data exists."""
        with tempfile.TemporaryDirectory() as tmpdir:
            video = Path(tmpdir) / "test.mp4"
            create_test_video(video)

            run_generate_gyroflow([
                str(video), "--preset", get_test_preset()
            ])

            gyroflow_file = video.with_suffix(".gyroflow")
            assert not gyroflow_file.exists(), ".gyroflow should not be created in dry run"

    def test_dry_run_already_exists_reports_skip(self):
        """Dry run with existing .gyroflow should indicate DRY RUN."""
        with tempfile.TemporaryDirectory() as tmpdir:
            video = Path(tmpdir) / "test.mp4"
            create_test_video(video)

            gyroflow_file = video.with_suffix(".gyroflow")
            gyroflow_file.write_text("{}")

            result = run_generate_gyroflow([
                str(video), "--preset", get_test_preset()
            ])

            assert "Already exists" in result.stderr
            assert "@@action=skipped" in result.stdout
            assert gyroflow_file.read_text() == "{}", "Existing file should not be modified"


class TestAlreadyExists:
    """Tests for idempotency."""

    def test_already_exists_skip(self):
        """If .gyroflow already exists, should skip even with --apply."""
        with tempfile.TemporaryDirectory() as tmpdir:
            video = Path(tmpdir) / "test.mp4"
            create_test_video(video)

            gyroflow_file = video.with_suffix(".gyroflow")
            gyroflow_file.write_text("{}")

            result = run_generate_gyroflow([
                str(video), "--preset", get_test_preset(), "--apply"
            ])

            assert "Already exists" in result.stderr
            assert "@@action=skipped" in result.stdout
            assert gyroflow_file.read_text() == "{}", "Existing file should not be modified"


class TestMotionDetection:
    """The motion check reads each track's handler and metadata format with ExifTool,
    which the app already bundles, rather than a separate stream prober."""

    def test_gyro_track_is_detected(self):
        """A video carrying a track named as gyro data has motion data."""
        with tempfile.TemporaryDirectory() as tmpdir:
            video = Path(tmpdir) / "motion.mp4"
            create_motion_video(video)
            assert generate_gyroflow.has_motion_data(video) is True

    def test_plain_video_has_no_motion_data(self):
        """A video with only a picture track has no motion data — checked, not unknown."""
        with tempfile.TemporaryDirectory() as tmpdir:
            video = Path(tmpdir) / "plain.mp4"
            create_test_video(video)
            assert generate_gyroflow.has_motion_data(video) is False


class TestMissingBinary:
    """Tests for missing Gyroflow binary."""

    def test_missing_binary_skips_gracefully(self):
        """Missing Gyroflow binary should skip gracefully, not crash the pipeline."""
        with tempfile.TemporaryDirectory() as tmpdir:
            video = Path(tmpdir) / "test.mp4"
            # Motion data, so the script gets past the motion check to the binary check
            create_motion_video(video)
            (Path(tmpdir) / "exiftool").symlink_to(SCRIPT_DIR / "tools" / "exiftool")

            # Point the script at a modified copy of the profiles file via the
            # JETLAG_PROFILES_FILE override — the shared repo file is never
            # touched, so this test is safe under parallel workers.
            with open(PROFILES_FILE) as f:
                data = yaml.safe_load(f)
            data["gyroflow"]["binary"] = "/nonexistent/path/to/gyroflow"
            profiles_copy = Path(tmpdir) / "media-profiles.yaml"
            with open(profiles_copy, "w") as f:
                yaml.dump(data, f, default_flow_style=False, sort_keys=False)

            env = os.environ.copy()
            env["JETLAG_PROFILES_FILE"] = str(profiles_copy)
            # Restrict PATH to tmpdir (exiftool) + essentials only,
            # so shutil.which("gyroflow") won't find a real install
            env["PATH"] = f"{tmpdir}:/usr/bin:/bin"
            # Nor an installed Gyroflow.app, which resolution checks before PATH
            env["JETLAG_APPLICATIONS_DIR"] = tmpdir
            env["JETLAG_TOOLS_DIR"] = tmpdir

            result = subprocess.run(
                [sys.executable, str(SCRIPT_DIR / "cli" / "generate_gyroflow.py"),
                 str(video), "--preset", get_test_preset(), "--apply"],
                capture_output=True, text=True, env=env, cwd=SCRIPT_DIR,
            )

            assert result.returncode == 0, "Missing binary should not crash — exit 0 and skip"
            assert "not found" in result.stderr.lower()
            assert "@@error=" in result.stdout
            assert "@@action=skipped" in result.stdout

    def test_nonexistent_file_emits_error(self):
        """@@error should be emitted for a nonexistent input file."""
        result = run_generate_gyroflow([
            "/nonexistent/file.mp4", "--preset", get_test_preset()
        ])

        assert result.returncode != 0
        assert "@@error=" in result.stdout


def installed_gyroflow_binary() -> Optional[str]:
    """The Gyroflow path download-gyroflow.sh --check reports, or None when absent."""
    check = subprocess.run([str(DOWNLOAD_GYROFLOW), "--check"], capture_output=True, text=True)
    fields = dict(
        line[2:].split("=", 1) for line in check.stdout.splitlines() if line.startswith("@@") and "=" in line
    )
    return fields.get("path") if fields.get("present") == "true" else None


class TestRealGyroflowExport:
    """The one test that runs the real Gyroflow CLI. A Gyroflow version bump
    relies on it to prove `--export-project` still writes a .gyroflow project
    next to a motion-track video, as JSON naming the clip and the app version."""

    def test_apply_writes_gyroflow_project_beside_clip(self):
        """Applying generate_gyroflow to a motion video makes the real Gyroflow
        write a parseable .gyroflow project for that clip."""
        binary = installed_gyroflow_binary()
        if binary is None:
            pytest.skip("Gyroflow is not installed")
        with tempfile.TemporaryDirectory() as tmpdir:
            video = Path(tmpdir) / "motion.mp4"
            create_motion_video(video)
            with open(PROFILES_FILE) as f:
                data = yaml.safe_load(f)
            data["gyroflow"]["binary"] = binary
            profiles_copy = Path(tmpdir) / "media-profiles.yaml"
            profiles_copy.write_text(yaml.dump(data, sort_keys=False))
            env = os.environ.copy()
            env["JETLAG_PROFILES_FILE"] = str(profiles_copy)

            result = subprocess.run(
                [sys.executable, str(SCRIPT_DIR / "cli" / "generate_gyroflow.py"),
                 str(video), "--preset", get_test_preset(), "--apply"],
                capture_output=True, text=True, env=env, cwd=SCRIPT_DIR,
            )

            project = video.with_suffix(".gyroflow")
            assert project.exists(), result.stdout + result.stderr
            document = json.loads(project.read_text())
            assert document["videofile"].endswith(video.name)
            assert isinstance(document["app_version"], str) and document["app_version"]


class TestBinaryResolution:
    """Tests for resolve_gyroflow_binary. Gyroflow is not bundled inside the
    signed Jetlag app: a bare CLI binary copied out of Gyroflow.app has an
    invalid signature and is missing its mdk/Qt frameworks. Resolution instead
    walks real installs in a fixed order — /Applications, the Jetlag-managed
    Application Support tools dir, $PATH, then the configured path."""

    @contextmanager
    def _isolated(self, applications: Path, tools: Path, path_dir: Optional[Path] = None):
        """Point resolution at synthetic directories instead of the real machine."""
        saved = {k: os.environ.get(k) for k in ("JETLAG_APPLICATIONS_DIR", "JETLAG_TOOLS_DIR", "PATH")}
        try:
            os.environ["JETLAG_APPLICATIONS_DIR"] = str(applications)
            os.environ["JETLAG_TOOLS_DIR"] = str(tools)
            os.environ["PATH"] = f"{path_dir}:/usr/bin:/bin" if path_dir else "/usr/bin:/bin"
            yield
        finally:
            for key, value in saved.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value

    def test_applications_install_wins_over_every_other_source(self):
        """A user's own /Applications/Gyroflow.app is the first choice, ahead of
        a Jetlag-installed copy, a $PATH binary, and a configured path."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            applications = root / "Applications"
            tools = root / "tools"
            path_dir = root / "bin"
            for d in (applications, tools, path_dir):
                d.mkdir()
            expected = make_gyroflow_app(applications)
            make_gyroflow_app(tools)
            make_gyroflow_binary(path_dir / "gyroflow")
            configured = make_gyroflow_binary(root / "gyroflow")

            with self._isolated(applications, tools, path_dir):
                assert generate_gyroflow.resolve_gyroflow_binary(str(configured)) == str(expected)

    def test_jetlag_tools_install_used_when_applications_empty(self):
        """The copy download-gyroflow.sh installs into Application Support is
        used when the user has no /Applications install."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            applications = root / "Applications"
            tools = root / "tools"
            path_dir = root / "bin"
            for d in (applications, tools, path_dir):
                d.mkdir()
            expected = make_gyroflow_app(tools)
            make_gyroflow_binary(path_dir / "gyroflow")
            configured = make_gyroflow_binary(root / "gyroflow")

            with self._isolated(applications, tools, path_dir):
                assert generate_gyroflow.resolve_gyroflow_binary(str(configured)) == str(expected)

    def test_path_binary_used_when_no_app_bundle_installed(self):
        """A gyroflow on $PATH (e.g. a Homebrew install) is used when neither
        app-bundle location has one."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            applications = root / "Applications"
            tools = root / "tools"
            path_dir = root / "bin"
            for d in (applications, tools, path_dir):
                d.mkdir()
            expected = make_gyroflow_binary(path_dir / "gyroflow")
            configured = make_gyroflow_binary(root / "gyroflow")

            with self._isolated(applications, tools, path_dir):
                assert generate_gyroflow.resolve_gyroflow_binary(str(configured)) == str(expected)

    def test_configured_path_is_the_last_resort(self):
        """The media-profiles.yaml binary path is used only when no install is
        found in either app location or on $PATH."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            applications = root / "Applications"
            tools = root / "tools"
            for d in (applications, tools):
                d.mkdir()
            configured = make_gyroflow_binary(root / "gyroflow")

            with self._isolated(applications, tools):
                assert generate_gyroflow.resolve_gyroflow_binary(str(configured)) == str(configured)

    def test_returns_none_when_nothing_found(self):
        """When no install exists anywhere, returns None so the caller can skip
        gracefully instead of crashing the pipeline."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            applications = root / "Applications"
            tools = root / "tools"
            for d in (applications, tools):
                d.mkdir()

            with self._isolated(applications, tools):
                assert generate_gyroflow.resolve_gyroflow_binary("/no/such/binary") is None

    def test_returns_none_when_only_too_old_installs_exist(self):
        """An install older than the pinned version is not used, so the caller
        skips as if Gyroflow were absent and the app offers the install."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            applications = root / "Applications"
            tools = root / "tools"
            path_dir = root / "bin"
            make_gyroflow_app(applications, OLDER_VERSION)
            make_gyroflow_app(tools, OLDER_VERSION)
            make_gyroflow_binary(path_dir / "gyroflow", OLDER_VERSION)
            configured = make_gyroflow_binary(root / "gyroflow", OLDER_VERSION)

            with self._isolated(applications, tools, path_dir):
                assert generate_gyroflow.resolve_gyroflow_binary(str(configured)) is None


class TestDownloadGyroflowCheck:
    """Tests for scripts/tools/download-gyroflow.sh --check, the presence probe
    the app polls to decide whether to show gyroflow features at all. It reports
    machine-readable presence data and must never download or write anything."""

    @staticmethod
    def _parse(stdout: str) -> dict[str, str]:
        return dict(
            line[2:].split("=", 1)
            for line in stdout.splitlines()
            if line.startswith("@@") and "=" in line
        )

    def _run_check(self, applications: Path, tools: Path, path_dir: Optional[Path] = None,
                   extra_args: Optional[list[str]] = None) -> subprocess.CompletedProcess:
        env = os.environ.copy()
        env["JETLAG_APPLICATIONS_DIR"] = str(applications)
        env["JETLAG_TOOLS_DIR"] = str(tools)
        env["PATH"] = f"{path_dir}:/usr/bin:/bin" if path_dir else "/usr/bin:/bin"
        return subprocess.run(
            [str(DOWNLOAD_GYROFLOW), "--check"] + (extra_args or []),
            capture_output=True, text=True, env=env,
        )

    def test_check_reports_absence_without_downloading(self):
        """With no install anywhere, --check reports @@present=false and leaves
        the tools directory untouched — the app must be able to poll cheaply
        without triggering a multi-hundred-MB download."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            applications = root / "Applications"
            tools = root / "tools"
            for d in (applications, tools):
                d.mkdir()

            result = self._run_check(applications, tools)

            assert result.returncode == 0, result.stderr
            assert self._parse(result.stdout)["present"] == "false"
            assert list(tools.iterdir()) == [], "--check must not install anything"

    def test_check_reports_existing_applications_install(self):
        """An existing /Applications install is reported, not re-downloaded."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            applications = root / "Applications"
            tools = root / "tools"
            for d in (applications, tools):
                d.mkdir()
            expected = make_gyroflow_app(applications)

            fields = self._parse(self._run_check(applications, tools).stdout)

            assert fields["present"] == "true"
            assert fields["path"] == str(expected)
            assert fields["source"] == "applications"

    def test_check_reports_jetlag_managed_install(self):
        """A copy previously installed into Application Support is reported with
        its own source, so the app can tell it apart from a user install."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            applications = root / "Applications"
            tools = root / "tools"
            for d in (applications, tools):
                d.mkdir()
            expected = make_gyroflow_app(tools)

            fields = self._parse(self._run_check(applications, tools).stdout)

            assert fields["present"] == "true"
            assert fields["path"] == str(expected)
            assert fields["source"] == "jetlag-tools"

    def test_check_reports_path_install(self):
        """A gyroflow on $PATH counts as present."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            applications = root / "Applications"
            tools = root / "tools"
            path_dir = root / "bin"
            for d in (applications, tools, path_dir):
                d.mkdir()
            expected = make_gyroflow_binary(path_dir / "gyroflow")

            fields = self._parse(self._run_check(applications, tools, path_dir).stdout)

            assert fields["present"] == "true"
            assert fields["path"] == str(expected)
            assert fields["source"] == "path"

    def test_check_reports_configured_path_last(self):
        """An explicitly configured binary is the final fallback."""
        with tempfile.TemporaryDirectory() as tmpdir:
            root = Path(tmpdir)
            applications = root / "Applications"
            tools = root / "tools"
            for d in (applications, tools):
                d.mkdir()
            configured = make_gyroflow_binary(root / "gyroflow")

            fields = self._parse(self._run_check(
                applications, tools, extra_args=["--configured", str(configured)]
            ).stdout)

            assert fields["present"] == "true"
            assert fields["path"] == str(configured)
            assert fields["source"] == "configured"

    def _empty_dirs(self, root: Path) -> tuple[Path, Path]:
        applications = root / "Applications"
        tools = root / "tools"
        for d in (applications, tools):
            d.mkdir()
        return applications, tools

    def test_older_applications_install_passed_over_for_sufficient_tools_install(self):
        """An /Applications install below the pinned version is skipped in
        favour of a Jetlag-managed copy that meets it."""
        with tempfile.TemporaryDirectory() as tmpdir:
            applications, tools = self._empty_dirs(Path(tmpdir))
            make_gyroflow_app(applications, OLDER_VERSION)
            expected = make_gyroflow_app(tools, PINNED_VERSION)

            fields = self._parse(self._run_check(applications, tools).stdout)

            assert fields["present"] == "true"
            assert fields["path"] == str(expected)
            assert fields["source"] == "jetlag-tools"
            assert fields["version"] == PINNED_VERSION

    @pytest.mark.parametrize("version", [PINNED_VERSION, NEWER_VERSION])
    def test_install_at_or_above_pinned_version_accepted_and_versioned(self, version: str):
        """An install exactly at the pinned version, or newer (e.g. a Homebrew
        cask), is used as-is and its version is reported."""
        with tempfile.TemporaryDirectory() as tmpdir:
            applications, tools = self._empty_dirs(Path(tmpdir))
            expected = make_gyroflow_app(applications, version)

            fields = self._parse(self._run_check(applications, tools).stdout)

            assert fields["present"] == "true"
            assert fields["path"] == str(expected)
            assert fields["version"] == version

    def test_only_too_old_install_reports_absent_and_names_it(self):
        """With only an install below the pinned version, --check reports it
        absent so the app offers the install, writes nothing, and says on
        stderr which install is too old and what the minimum is."""
        with tempfile.TemporaryDirectory() as tmpdir:
            applications, tools = self._empty_dirs(Path(tmpdir))
            old = make_gyroflow_app(applications, OLDER_VERSION)

            result = self._run_check(applications, tools)

            assert self._parse(result.stdout)["present"] == "false"
            assert list(tools.iterdir()) == []
            assert str(old) in result.stderr
            assert OLDER_VERSION in result.stderr
            assert PINNED_VERSION in result.stderr

    def test_unreadable_version_counts_as_too_old(self):
        """A binary whose --version gives no X.Y.Z is treated as too old."""
        with tempfile.TemporaryDirectory() as tmpdir:
            applications, tools = self._empty_dirs(Path(tmpdir))
            binary = make_gyroflow_app(applications)
            binary.write_text("#!/bin/bash\necho gyroflow\n")

            fields = self._parse(self._run_check(applications, tools).stdout)

            assert fields["present"] == "false"

    def test_version_read_past_debug_log_lines(self):
        """The real CLI logs other versions (e.g. Qt 6.4.3) before its own
        "Gyroflow vX.Y.Z" line; only Gyroflow's own version is judged."""
        with tempfile.TemporaryDirectory() as tmpdir:
            applications, tools = self._empty_dirs(Path(tmpdir))
            binary = make_gyroflow_app(applications)
            binary.write_text(
                "#!/bin/bash\n"
                "echo '[DEBUG] gyroflow: [in main] Qt version: 99.4.3'\n"
                f"echo 'Gyroflow v{OLDER_VERSION}'\n"
            )

            fields = self._parse(self._run_check(applications, tools).stdout)

            assert fields["present"] == "false"

    def test_install_target_is_never_inside_the_app_bundle(self):
        """The installer writes to Application Support, never into the signed
        Jetlag.app — writing there would break its code signature."""
        body = DOWNLOAD_GYROFLOW.read_text()
        assert "Application Support/Jetlag/tools" in body
        assert "Contents/Resources" not in body


@pytest.mark.skipif(sys.platform != "darwin", reason="installs from a disk image with hdiutil")
class TestDownloadGyroflowInstall:
    """download-gyroflow.sh installs from JETLAG_GYROFLOW_DMG_URL when set, so
    the gyroflow-bump workflow installs exactly the DMG it verified against the
    release's sha256 digest rather than a second, unverified download."""

    def test_installs_the_app_from_the_given_dmg(self, tmp_path):
        """The Gyroflow.app inside the DMG at the given file:// URL becomes the
        Jetlag tools install, and is reported as present at its version."""
        source = tmp_path / "dmg-source"
        make_gyroflow_app(source, PINNED_VERSION)
        dmg = tmp_path / "Gyroflow.dmg"
        subprocess.run(["hdiutil", "create", "-quiet", "-srcfolder", str(source), "-format", "UDZO",
                        str(dmg)], check=True)
        applications = tmp_path / "Applications"
        tools = tmp_path / "tools"
        applications.mkdir()
        env = os.environ.copy()
        env.update({
            "JETLAG_APPLICATIONS_DIR": str(applications),
            "JETLAG_TOOLS_DIR": str(tools),
            "JETLAG_GYROFLOW_DMG_URL": dmg.as_uri(),
            "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
        })

        result = subprocess.run([str(DOWNLOAD_GYROFLOW)], capture_output=True, text=True, env=env)

        installed = tools / "Gyroflow.app" / "Contents" / "MacOS" / "gyroflow"
        assert TestDownloadGyroflowCheck._parse(result.stdout) == {
            "present": "true", "path": str(installed), "source": "jetlag-tools",
            "version": PINNED_VERSION,
        }, result.stderr


class TestPreset:
    """Tests for preset passing."""

    def test_preset_argument_accepted(self):
        """The --preset argument should be accepted without error."""
        with tempfile.TemporaryDirectory() as tmpdir:
            video = Path(tmpdir) / "test.mp4"
            create_test_video(video)

            preset = json.dumps({
                "stabilization": {
                    "max_zoom": 110.0,
                    "adaptive_zoom_window": 20.0,
                    "adaptive_zoom_method": 1
                }
            })

            result = run_generate_gyroflow([
                str(video), "--preset", preset
            ])

            assert result.returncode == 0, f"Preset should be accepted. stderr: {result.stderr}"


class TestFileNotFound:
    """Tests for missing input files."""

    def test_nonexistent_file_error(self):
        """Should error clearly for nonexistent file."""
        result = run_generate_gyroflow([
            "/nonexistent/file.mp4", "--preset", get_test_preset()
        ])

        assert result.returncode != 0
        assert "not found" in result.stderr.lower() or "ERROR" in result.stderr


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
