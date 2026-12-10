"""
Tests for design/generate-colorsets.py.

The script keeps the macOS app's colour sets in step with design/tokens.json.
Its --check mode is the drift guard: it must pass when the colour sets were
written from the current tokens, and fail when a token changes without the
colour sets being regenerated (or a colour set is missing).

Each colour set carries a light-mode and a dark-mode appearance. The
light-mode value must be readable on a white window, because the dark-mode
values (bright neon on near-black) are not.

Run: python3 -m unittest discover design/tests
"""
import contextlib
import importlib.util
import io
import json
import os
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(__file__), "..", "generate-colorsets.py")


def load_script():
    spec = importlib.util.spec_from_file_location("generate_colorsets", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ThemeNamesTests(unittest.TestCase):
    # The app reads camera colour sets by name in Theme.swift (Theme.Camera). A set
    # generated here but not named there would never be shown; a name there with no
    # set would draw nothing. AccentColor is read by SwiftUI itself, not by name.
    def test_every_camera_colorset_is_named_in_theme(self):
        gen = load_script()
        theme_path = os.path.join(os.path.dirname(__file__), "..", "..", "macos", "Sources", "Theme.swift")
        with open(theme_path) as f:
            theme = f.read()
        names = [n for n in gen.COLORSET_MAP.values() if n.startswith("Camera")]
        self.assertTrue(names)
        for name in names:
            self.assertIn(f'"{name}"', theme, name)


class CheckModeTests(unittest.TestCase):
    def setUp(self):
        self.gen = load_script()
        self.tmp = tempfile.TemporaryDirectory()
        self.gen.XCASSETS_PATH = self.tmp.name
        with open(self.gen.TOKENS_PATH) as f:
            tokens = json.load(f)
        self.colors, self.light = tokens["colors"], tokens["light-mode"]
        with contextlib.redirect_stdout(io.StringIO()):
            self.gen.write(self.colors, self.light)

    def tearDown(self):
        self.tmp.cleanup()

    def check(self, colors, light=None):
        with contextlib.redirect_stdout(io.StringIO()):
            return self.gen.check(colors, self.light if light is None else light)

    # Freshly written colour sets are in step with the tokens they came from.
    def test_check_passes_after_write(self):
        self.assertEqual(self.check(self.colors), 0)

    # A token edited without regenerating is reported as drift for that colour set only.
    def test_check_reports_changed_token(self):
        changed = dict(self.colors, **{"accent": "#ff0000"})
        self.assertEqual(self.check(changed), 1)

    # A light-mode value edited without regenerating is drift too.
    def test_check_reports_changed_light_mode_value(self):
        changed = dict(self.light, **{"accent": "#000000"})
        self.assertEqual(self.check(self.colors, changed), 1)

    # A deleted colour set counts as drift rather than crashing the check.
    def test_check_reports_missing_colorset(self):
        os.remove(self.gen.contents_path("AccentColor"))
        self.assertEqual(self.check(self.colors), 1)

    # Every colour set the app reads by name is generated from a token.
    def test_map_covers_tokens(self):
        for token in self.gen.COLORSET_MAP:
            self.assertIn(token, self.colors)
            self.assertIn(token, self.light, f"{token} has no light-mode value")

    # The light appearance is the light-mode value and the dark appearance the
    # token's own value, so a white window never shows the bright neon.
    def test_colorset_has_light_and_dark_appearances(self):
        with open(self.gen.contents_path("AccentColor")) as f:
            entries = json.load(f)["colors"]
        by_appearance = {
            tuple(a["value"] for a in e.get("appearances", [])) or ("light",): e["color"]["components"]
            for e in entries
        }
        def hex_of(c):
            return "#" + "".join(f"{round(float(c[k]) * 255):02x}" for k in ("red", "green", "blue"))
        self.assertEqual(hex_of(by_appearance[("light",)]), self.light["accent"])
        self.assertEqual(hex_of(by_appearance[("dark",)]), self.colors["accent"])


def luminance(hex_color):
    def channel(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    h = hex_color.lstrip("#")
    r, g, b = (channel(int(h[i:i + 2], 16)) for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


class ContrastTests(unittest.TestCase):
    # WCAG AA asks 4.5:1 for normal text. The app draws text and symbols in
    # these colours, so each light-mode value must reach it on white, and each
    # dark-mode value on the dark backgrounds.
    def test_light_mode_values_are_readable_on_white(self):
        with open(load_script().TOKENS_PATH) as f:
            tokens = json.load(f)
        for name, value in tokens["light-mode"].items():
            with self.subTest(token=name):
                self.assertGreaterEqual(contrast(value, "#ffffff"), 4.5)

    def test_dark_mode_values_are_readable_on_dark_backgrounds(self):
        with open(load_script().TOKENS_PATH) as f:
            tokens = json.load(f)
        for name in load_script().COLORSET_MAP:
            for bg in ("bg-primary", "bg-elevated"):
                with self.subTest(token=name, background=bg):
                    self.assertGreaterEqual(contrast(tokens["colors"][name], tokens["colors"][bg]), 4.5)


if __name__ == "__main__":
    unittest.main()
