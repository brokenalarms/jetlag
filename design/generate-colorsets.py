#!/usr/bin/env python3
"""
Generate Xcode .colorset JSON files from design/tokens.json.

Usage:
    python3 design/generate-colorsets.py           # write the color sets
    python3 design/generate-colorsets.py --check   # exit 1 if any differ from tokens

Writes color sets to macos/Sources/Assets.xcassets/ so the macOS app and
website always share the same hex values from a single source of truth.

COLORSET_MAP lists every token the app reads (Theme.swift). The background
tokens are web-only: the app uses system backgrounds.

Each color set has two appearances: the token's value for dark mode, and its
"light-mode" value for light mode, where the bright dark-mode value would be
unreadable on a white window. Every mapped token must have a light-mode value.
"""
import argparse
import json
import os
import sys

COLORSET_MAP = {
    "accent":           "AccentColor",
    "camera-gopro":     "CameraGoPro",
    "camera-apple":     "CameraApple",
    "camera-dji":       "CameraDJI",
    "camera-insta360":  "CameraInsta360",
    "camera-sony":      "CameraSony",
    "camera-fujifilm":  "CameraFujifilm",
    "camera-canon":     "CameraCanon",
}

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TOKENS_PATH = os.path.join(SCRIPT_DIR, "tokens.json")
XCASSETS_PATH = os.path.join(SCRIPT_DIR, "../macos/Sources/Assets.xcassets")


def hex_to_rgb_float(hex_color: str) -> tuple[float, float, float]:
    h = hex_color.lstrip("#")
    return int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0


def _color(hex_color: str) -> dict:
    r, g, b = hex_to_rgb_float(hex_color)
    return {
        "color-space": "srgb",
        "components": {
            "alpha": "1.000",
            "red":   f"{r:.3f}",
            "green": f"{g:.3f}",
            "blue":  f"{b:.3f}",
        },
    }


def make_colorset(dark_hex: str, light_hex: str) -> dict:
    return {
        "colors": [
            {"color": _color(light_hex), "idiom": "universal"},
            {
                "appearances": [{"appearance": "luminosity", "value": "dark"}],
                "color": _color(dark_hex),
                "idiom": "universal",
            },
        ],
        "info": {"author": "xcode", "version": 1},
    }


def colorset_text(dark_hex: str, light_hex: str) -> str:
    return json.dumps(make_colorset(dark_hex, light_hex), indent=2) + "\n"


def contents_path(colorset_name: str) -> str:
    return os.path.join(XCASSETS_PATH, f"{colorset_name}.colorset", "Contents.json")


def write(colors: dict, light: dict) -> None:
    for token_key, colorset_name in COLORSET_MAP.items():
        path = contents_path(colorset_name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(colorset_text(colors[token_key], light[token_key]))
        print(f"  {colorset_name}.colorset  (dark {colors[token_key]}, light {light[token_key]})")
    print("Done.")


def check(colors: dict, light: dict) -> int:
    """Return the number of color sets that are missing or differ from tokens."""
    drifted = 0
    for token_key, colorset_name in COLORSET_MAP.items():
        path = contents_path(colorset_name)
        expected = make_colorset(colors[token_key], light[token_key])
        try:
            with open(path) as f:
                actual = json.load(f)
        except FileNotFoundError:
            print(f"  missing: {colorset_name}.colorset (token {token_key})")
            drifted += 1
            continue
        if actual != expected:
            print(f"  differs: {colorset_name}.colorset (token {token_key} = {colors[token_key]})")
            drifted += 1
    if drifted:
        print("Color sets are out of date. Run: python3 design/generate-colorsets.py")
    else:
        print("Color sets match design/tokens.json.")
    return drifted


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("--check", action="store_true",
                        help="compare color sets with tokens without writing; exit 1 on drift")
    args = parser.parse_args()

    with open(TOKENS_PATH) as f:
        tokens = json.load(f)
    colors, light = tokens["colors"], tokens["light-mode"]

    if args.check:
        sys.exit(1 if check(colors, light) else 0)
    write(colors, light)


if __name__ == "__main__":
    main()
