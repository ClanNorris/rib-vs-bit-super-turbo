#!/usr/bin/env python3
"""
recolor_frog_sprite.py

Generates a new frog-pack color variant from an existing spritesheet by
reassigning hue in HSV space, while leaving saturation and value (and
therefore all shading, highlights, and outlines) untouched.

Why this works for this pack specifically: the frog-pack-1 / frog-pack-2
color variants (blue, green, purple, brown, etc.) were confirmed to share
byte-identical alpha masks -- same line art, just recolored -- and the
"colorful" (non-outline, non-eye) pixels in a given sheet cluster tightly
around a single hue. That means a flat "set hue to X for every sufficiently
saturated pixel" pass reproduces a clean recolor without redrawing anything.

This is plain pixel math (numpy), not generative AI -- important because the
source pack's license explicitly forbids running its assets through
generative AI software. Recoloring this way stays inside "modify to suit
your needs," which the license does permit.

Frame positions are never touched, only pixel color, so the output stays
aligned with any same-layout overlay file (e.g. a hats/ accessory sheet
built for the original pack).

Usage:
    python3 recolor_frog_sprite.py <input.png> <output.png> --hue <degrees> [--sat-threshold 0.15]

Example (this is how frog_red_spritesheet.png was generated):
    python3 recolor_frog_sprite.py \\
        ../assets/reference/frog-pack-1/frog_blue_spritesheet.png \\
        ../assets/reference/frog-pack-1/frog_red_spritesheet.png \\
        --hue 0

Common hue starting points (degrees, 0-360):
    red 0   orange 30   yellow 60   green 120   cyan 180   blue 210
    purple 270   pink/magenta 330

--sat-threshold controls how "colorful" a pixel must be before its hue gets
reassigned. Default 0.15 leaves near-gray pixels (outlines, eye whites,
pupils) alone. Lower it if a lightly-tinted highlight isn't picking up the
new color; raise it if something that should stay neutral (like a belly
highlight) is shifting when it shouldn't.
"""

import argparse
import numpy as np
from PIL import Image


def rgb_to_hsv(rgb):
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    maxc = np.max(rgb, axis=-1)
    minc = np.min(rgb, axis=-1)
    v = maxc
    delta = maxc - minc
    s = np.where(maxc == 0, 0, delta / np.where(maxc == 0, 1, maxc))
    rc = np.where(delta == 0, 0, (maxc - r) / np.where(delta == 0, 1, delta))
    gc = np.where(delta == 0, 0, (maxc - g) / np.where(delta == 0, 1, delta))
    bc = np.where(delta == 0, 0, (maxc - b) / np.where(delta == 0, 1, delta))
    h = np.zeros_like(v)
    mask_r = (maxc == r) & (delta != 0)
    mask_g = (maxc == g) & (delta != 0)
    mask_b = (maxc == b) & (delta != 0)
    h[mask_r] = (bc[mask_r] - gc[mask_r])
    h[mask_g] = 2.0 + rc[mask_g] - bc[mask_g]
    h[mask_b] = 4.0 + gc[mask_b] - rc[mask_b]
    h = (h / 6.0) % 1.0
    return h, s, v


def hsv_to_rgb(h, s, v):
    i = np.floor(h * 6.0)
    f = h * 6.0 - i
    p = v * (1.0 - s)
    q = v * (1.0 - s * f)
    t = v * (1.0 - s * (1.0 - f))
    i = i.astype(int) % 6
    r = np.select([i == 0, i == 1, i == 2, i == 3, i == 4, i == 5], [v, q, p, p, t, v])
    g = np.select([i == 0, i == 1, i == 2, i == 3, i == 4, i == 5], [t, v, v, q, p, p])
    b = np.select([i == 0, i == 1, i == 2, i == 3, i == 4, i == 5], [p, p, t, v, v, q])
    return np.stack([r, g, b], axis=-1)


def recolor(input_path, output_path, hue_degrees, sat_threshold=0.15):
    img = Image.open(input_path).convert("RGBA")
    arr = np.array(img).astype(np.float32)
    rgb = arr[:, :, :3] / 255.0
    alpha = arr[:, :, 3]

    h, s, v = rgb_to_hsv(rgb)
    sat_mask = (s > sat_threshold) & (alpha > 0)

    h_new = h.copy()
    h_new[sat_mask] = (hue_degrees % 360) / 360.0

    rgb_new = hsv_to_rgb(h_new, s, v)
    out = np.zeros_like(arr)
    out[:, :, :3] = np.clip(rgb_new * 255, 0, 255)
    out[:, :, 3] = alpha

    Image.fromarray(out.astype(np.uint8), "RGBA").save(output_path)
    print(f"Recolored {int(sat_mask.sum())} / {int((alpha > 0).sum())} non-transparent pixels.")
    print(f"Saved: {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Recolor a frog-pack spritesheet via HSV hue reassignment.")
    parser.add_argument("input", help="Path to an existing color-variant spritesheet PNG.")
    parser.add_argument("output", help="Path to write the new recolored PNG.")
    parser.add_argument("--hue", type=float, required=True, help="Target hue in degrees (0-360). 0=red, 120=green, 210=blue, 270=purple.")
    parser.add_argument("--sat-threshold", type=float, default=0.15, help="Saturation cutoff below which pixels are left unrecolored (outlines/eyes/highlights). Default 0.15.")
    args = parser.parse_args()

    recolor(args.input, args.output, args.hue, args.sat_threshold)
