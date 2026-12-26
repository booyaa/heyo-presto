#!/usr/bin/env -S uv run --script
#
# /// script
# requires-python = ">=3.12"
# dependencies = ["pillow"]
# ///
"""Turn a Squibble drawing into an animated GIF.

Requires Pillow:  pip install pillow
Usage:            python squibble2gif.py drawing.squibble --speed 2
"""
import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

SIZE = 480  # Squibble canvas is 480 x 480


def positive(text):
    value = float(text)
    if not value > 0:
        raise argparse.ArgumentTypeError("must be greater than 0")
    return value


def load(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if data["app"] != "Squibble":
            raise ValueError("not a Squibble file")
        strokes = []
        for s in data["strokes"]:
            c, p = s["c"], [int(v) for v in s["p"]]
            rgb = tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
            if p and len(p) % 3 == 0:
                strokes.append((rgb, max(1, int(s["s"]) // 2), p))
    except (OSError, ValueError, KeyError, TypeError) as e:
        sys.exit(f"Could not read {path}: {e}")
    if not strokes:
        sys.exit(f"{path} has no strokes to draw")
    return strokes


def dab(draw, x0, y0, x1, y1, r, fill):
    """Stamp overlapping circles, the same way the Presto does."""
    dx, dy = x1 - x0, y1 - y0
    n = max(abs(dx), abs(dy)) // max(1, r // 3) + 1
    for i in range(1, n + 1):
        x, y = x0 + dx * i // n, y0 + dy * i // n
        draw.ellipse((x - r, y - r, x + r, y + r), fill=fill)


def render(strokes, speed, fps, max_pause, hold):
    # One shared palette, white first, so colours stay exact in every frame.
    colours = list(dict.fromkeys([(255, 255, 255)] + [s[0] for s in strokes]))
    if len(colours) > 256:
        sys.exit("A GIF can hold at most 256 colours; this drawing uses more.")

    canvas = Image.new("P", (SIZE, SIZE), 0)
    canvas.putpalette([v for rgb in colours for v in rgb])
    draw = ImageDraw.Draw(canvas)

    step = max(2, round(100 / fps)) * 10  # GIF timing is in 10 ms units
    frames, durations = [], []
    elapsed, shown = 0, 0

    for rgb, r, p in strokes:
        fill = colours.index(rgb)
        for i in range(0, len(p), 3):
            elapsed += min(p[i + 2], max_pause)
            tick = int(elapsed / speed // step)
            if tick > shown:  # save the picture as it stood until now
                frames.append(canvas.copy())
                durations.append((tick - shown) * step)
                shown = tick
            j = i - 3 if i else 0
            dab(draw, p[j], p[j + 1], p[i], p[i + 1], r, fill)

    frames.append(canvas)
    durations.append(step + hold)
    return frames, durations


def main():
    ap = argparse.ArgumentParser(description="Turn a .squibble file into an animated GIF.")
    ap.add_argument("input", type=Path, help=".squibble file")
    ap.add_argument("-o", "--output", type=Path, help="GIF to write (default: same name as input)")
    ap.add_argument("-s", "--speed", type=positive, default=1.0,
                    help="playback speed: 2 is twice as fast, 0.5 is half (default: 1)")
    ap.add_argument("--fps", type=positive, default=25, help="frame rate, up to 50 (default: 25)")
    ap.add_argument("--max-pause", type=int, default=1000,
                    help="shorten longer pauses to this many ms (default: 1000)")
    ap.add_argument("--hold", type=int, default=3000,
                    help="ms to show the finished picture (default: 3000)")
    args = ap.parse_args()

    out = args.output or args.input.with_suffix(".gif")
    frames, durations = render(load(args.input), args.speed, args.fps,
                               args.max_pause, args.hold)
    frames[0].save(out, save_all=True, append_images=frames[1:],
                   duration=durations, loop=0, optimize=False)
    print(f"Wrote {out}: {len(frames)} frames, {sum(durations) / 1000:.1f} s per loop")


if __name__ == "__main__":
    main()