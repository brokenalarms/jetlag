"""
Tests for design/generate-app-icon.py.

The Jetlag mark is a globe crossed by a playhead. Its shape rests on two
rules about the playhead, and the tests hold the geometry to them at both
sizes the generator draws (DETAILED for 64 px and up, SMALL for favicons):

- the head and line are one shape sitting on the globe: the head narrows
  into the line just inside the globe's top edge, never above it with a gap;
- the line runs past the bottom of the globe by exactly as far as the head
  stands above the top, so the playhead neither stops part-way into the
  globe's outline nor overshoots unevenly.

The committed favicon.svg is also checked against what the generator writes
now, so a change to the geometry or the colour tokens can't land without the
file being regenerated. The PNG checks need Pillow and are skipped without it.

Run: python3 -m unittest discover design/tests
"""
import importlib.util
import os
import unittest

SCRIPT = os.path.join(os.path.dirname(__file__), "..", "generate-app-icon.py")


def load_script():
    spec = importlib.util.spec_from_file_location("generate_app_icon", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


gen = load_script()

try:
    import PIL  # noqa: F401
    HAVE_PILLOW = True
except ImportError:
    HAVE_PILLOW = False


class PlayheadGeometryTests(unittest.TestCase):
    PRESETS = {"detailed": gen.DETAILED, "small": gen.SMALL}

    # The overshoot below the globe equals the head's height above it, so the
    # mark is symmetrical top to bottom at every size.
    def test_line_overshoots_globe_by_the_head_height_above_it(self):
        for name, preset in self.PRESETS.items():
            with self.subTest(preset=name):
                g = gen.playhead(preset)
                above = g.globe_top - g.head_top
                below = g.line_end - g.globe_bottom
                self.assertGreater(above, 0, "head should stand above the globe")
                self.assertAlmostEqual(above, below, places=6,
                                       msg=f"head stands {above} above the globe but the line ends {below} below it")

    # The head narrows into the line inside the globe's stroke, so head and
    # line read as one shape resting on the globe rather than floating over it.
    def test_head_joins_line_inside_the_globe_stroke(self):
        for name, preset in self.PRESETS.items():
            with self.subTest(preset=name):
                g = gen.playhead(preset)
                stroke_inner_top = g.globe_top + preset.globe_stroke
                self.assertTrue(g.globe_top < g.joint < stroke_inner_top,
                                f"joint at {g.joint}, globe stroke spans {g.globe_top}..{stroke_inner_top}")

    # The whole playhead stays on the tile, so no icon size crops it.
    def test_playhead_fits_inside_the_tile(self):
        for name, preset in self.PRESETS.items():
            with self.subTest(preset=name):
                g = gen.playhead(preset)
                self.assertGreater(g.head_top, gen.TILE_MIN)
                self.assertLess(g.line_end, gen.TILE_MAX)

    # The dashed meridian is what makes the circle read as a globe, so both
    # presets keep it; the small one uses longer dashes so they still resolve.
    def test_both_presets_keep_the_dashed_meridian(self):
        self.assertIn("stroke-dasharray", gen.mark_svg(gen.DETAILED))
        self.assertIn("stroke-dasharray", gen.mark_svg(gen.SMALL))
        self.assertGreater(gen.SMALL.dash, gen.DETAILED.dash)


class CommittedFilesTests(unittest.TestCase):
    # favicon.svg in web/public is exactly what the generator produces from
    # the current geometry and tokens.
    def test_committed_favicon_svg_matches_generator(self):
        committed = gen.FAVICON_SVG_PATH.read_text()
        self.assertEqual(committed, gen.favicon_svg(),
                         "web/public/favicon.svg is stale: run python3 design/generate-app-icon.py")

    # The playhead is drawn in the brand pink from design/tokens.json.
    def test_playhead_colour_comes_from_tokens(self):
        self.assertIn(f'fill="{gen.token_hex("neon-pink")}"', gen.favicon_svg())


@unittest.skipUnless(HAVE_PILLOW, "Pillow not installed")
class RenderedPngTests(unittest.TestCase):
    # The macOS icon follows the platform's icon shape: transparent corners
    # around an opaque rounded square, rather than a full-bleed square.
    def test_app_icon_has_macos_shape(self):
        img = gen.render_app_icon()
        self.assertEqual(img.size, (1024, 1024))
        self.assertEqual(img.getpixel((10, 10))[3], 0, "corner should be transparent")
        inset = gen.MAC_BODY_INSET
        self.assertEqual(img.getpixel((inset + 40, 512))[3], 255, "tile should be opaque")

    # The playhead's pink is present where the line crosses the globe's centre.
    def test_app_icon_draws_playhead_through_centre(self):
        img = gen.render_app_icon()
        self.assertEqual(img.getpixel((512, 512))[:3], gen.hex_rgb(gen.PLAYHEAD))

    # Touch icon is opaque full bleed (iOS rounds it); favicon is 32 px.
    def test_web_icon_sizes(self):
        touch = gen.render_touch_icon()
        self.assertEqual((touch.size, touch.mode), ((180, 180), "RGB"))
        self.assertEqual(gen.render_favicon().size, (32, 32))


if __name__ == "__main__":
    unittest.main()
