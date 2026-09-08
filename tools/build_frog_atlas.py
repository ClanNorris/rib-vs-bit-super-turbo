#!/usr/bin/env python3
"""
build_frog_atlas.py

Builds assets/reference/frog-pack-1/frog_atlas.json, a Phaser-compatible
(TexturePacker hash-array) texture atlas for frog_blue_spritesheet.png.

Why this exists: frog_blue_spritesheet.png has 20 frames that are only
identifiable by pixel position, not by pose. Frame boundaries are found by
connected-component analysis on the alpha channel (pure numpy, no PIL --
this repo's environment doesn't have Pillow installed and installing it
isn't appropriate for a one-off asset-metadata script). The frame-index ->
pose-name mapping below was derived by hand: rendering each frame at high
zoom and reading eye state (normal / white-and-shocked), body silhouette
(compact-sitting / elongated-airborne), and belly shading (plain / lighter
throat-pouch patch). See the "Frame spritesheet: pose classification" plan
for the full reasoning -- summarized:

  - idle:            flat mouth, plain eyes, compact sitting body.
                      Frames 0/1/2/4 are byte-identical (a held pose
                      repeated for timing), 5/6/8/10/15/19 are near-
                      duplicates (breathing/blink micro-variation).
  - idle_judging:     frame 11 -- same silhouette family as idle, but the
                      single most pixel-divergent member of that cluster.
                      Lower-confidence than the others: no manifest ships
                      with this pack, so this is inferred from pixel-diff
                      magnitude, not an obviously different pose. Easy to
                      rename if a closer look in-engine says otherwise.
  - croak:            visible lighter throat-pouch patch on the belly.
  - jump:             13 = crouch/reach windup (taller box, front leg
                      raised), 17 = full airborne stretch (most elongated
                      frame in the sheet, legs trailing).
  - hurt_sitting:     white/wide shocked eyes, grounded compact body.
  - hurt_jumping:     white/wide shocked eyes AND the elongated airborne
                      body shape (frame 9 is the only frame with both).

All 6 color variants (blue/green/red/purple/teal/magenta) were confirmed
pixel-position-identical, so this one atlas is reused for all of them --
point meta.image at whichever color PNG is loaded.

Usage:
    python3 build_frog_atlas.py
"""

import json
from collections import deque

import numpy as np

REPO_ROOT_MARKER = "assets"
SHEET_PATH = "assets/reference/frog-pack-1/frog_blue_spritesheet.png"
OUT_PATH = "assets/reference/frog-pack-1/frog_atlas.json"

# frame index (by position, row-major top-to-bottom then left-to-right) -> name
FRAME_NAMES = {
    0: "idle_0",
    1: "idle_1",
    2: "idle_2",
    4: "idle_3",
    5: "idle_4",
    6: "idle_5",
    8: "idle_6",
    10: "idle_7",
    15: "idle_8",
    19: "idle_9",
    11: "idle_judging_0",
    7: "croak_0",
    12: "croak_1",
    16: "croak_2",
    13: "jump_0",
    17: "jump_1",
    3: "hurt_sitting_0",
    14: "hurt_sitting_1",
    18: "hurt_sitting_2",
    9: "hurt_jumping_0",
}


def read_png_alpha_and_size(path):
    """Minimal PNG reader: returns (width, height, alpha_channel as HxW uint8 array).

    Pure-stdlib (zlib) decoder for 8-bit RGBA/RGB, non-interlaced PNGs --
    which is what this asset pack uses. Avoids requiring Pillow.
    """
    import struct
    import zlib

    with open(path, "rb") as f:
        data = f.read()

    assert data[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    pos = 8
    width = height = bit_depth = color_type = None
    idat = b""
    while pos < len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        ctype = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + length]
        if ctype == b"IHDR":
            width, height, bit_depth, color_type = struct.unpack(">IIBB", chunk[:10])
        elif ctype == b"IDAT":
            idat += chunk
        elif ctype == b"IEND":
            break
        pos += 12 + length

    assert bit_depth == 8, f"unsupported bit depth {bit_depth}"
    assert color_type in (2, 6), f"unsupported color type {color_type}"
    channels = 4 if color_type == 6 else 3

    raw = zlib.decompress(idat)
    stride = width * channels
    out = np.zeros((height, width, channels), dtype=np.uint8)
    prev = np.zeros(stride, dtype=np.uint8)
    p = 0
    for y in range(height):
        filt = raw[p]
        p += 1
        line = np.frombuffer(raw[p:p + stride], dtype=np.uint8).astype(np.int16)
        p += stride

        recon = np.zeros(stride, dtype=np.int16)
        if filt == 0:
            recon[:] = line
        elif filt == 1:  # Sub
            for i in range(stride):
                a = recon[i - channels] if i >= channels else 0
                recon[i] = (line[i] + a) & 0xFF
        elif filt == 2:  # Up
            recon[:] = (line + prev) & 0xFF
        elif filt == 3:  # Average
            for i in range(stride):
                a = recon[i - channels] if i >= channels else 0
                b = prev[i]
                recon[i] = (line[i] + ((int(a) + int(b)) // 2)) & 0xFF
        elif filt == 4:  # Paeth
            for i in range(stride):
                a = int(recon[i - channels]) if i >= channels else 0
                b = int(prev[i])
                c = int(prev[i - channels]) if i >= channels else 0
                p0 = a + b - c
                pa, pb, pc = abs(p0 - a), abs(p0 - b), abs(p0 - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                recon[i] = (line[i] + pr) & 0xFF
        else:
            raise ValueError(f"unknown filter type {filt}")

        out[y] = recon.astype(np.uint8).reshape(width, channels)
        prev = recon.astype(np.uint8)

    if channels == 4:
        alpha = out[:, :, 3]
    else:
        alpha = np.full((height, width), 255, dtype=np.uint8)
    return width, height, alpha


def find_frames(alpha):
    """Connected-component bounding boxes (8-connectivity) on alpha > 10."""
    h, w = alpha.shape
    mask = alpha > 10
    labels = np.zeros((h, w), dtype=np.int32)
    current = 0
    for y in range(h):
        for x in range(w):
            if mask[y, x] and labels[y, x] == 0:
                current += 1
                q = deque([(y, x)])
                labels[y, x] = current
                while q:
                    cy, cx = q.popleft()
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            if dy == 0 and dx == 0:
                                continue
                            ny, nx = cy + dy, cx + dx
                            if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and labels[ny, nx] == 0:
                                labels[ny, nx] = current
                                q.append((ny, nx))

    boxes = []
    for lbl in range(1, current + 1):
        ys, xs = np.where(labels == lbl)
        x0, x1 = int(xs.min()), int(xs.max())
        y0, y1 = int(ys.min()), int(ys.max())
        boxes.append({
            "x": x0, "y": y0,
            "w": x1 - x0 + 1, "h": y1 - y0 + 1,
            "cx": (x0 + x1) / 2, "cy": (y0 + y1) / 2,
        })

    # sort into row-major reading order: bucket by row (cy rounded to
    # nearest 20px band), then left-to-right within each row.
    boxes.sort(key=lambda b: (round(b["cy"] / 20), b["cx"]))
    for i, b in enumerate(boxes):
        b["index"] = i
    return boxes


def build_atlas(sheet_path, out_path, image_name):
    width, height, alpha = read_png_alpha_and_size(sheet_path)
    boxes = find_frames(alpha)

    if len(boxes) != len(FRAME_NAMES):
        raise ValueError(
            f"expected {len(FRAME_NAMES)} frames, found {len(boxes)} -- "
            "source spritesheet may have changed; re-derive FRAME_NAMES."
        )

    max_w = max(b["w"] for b in boxes)
    max_h = max(b["h"] for b in boxes)

    frames = {}
    for b in boxes:
        name = FRAME_NAMES.get(b["index"])
        if name is None:
            raise ValueError(f"no name mapped for frame index {b['index']}")
        off_x = (max_w - b["w"]) // 2
        off_y = (max_h - b["h"]) // 2
        frames[name] = {
            "frame": {"x": b["x"], "y": b["y"], "w": b["w"], "h": b["h"]},
            "rotated": False,
            "trimmed": True,
            "spriteSourceSize": {"x": off_x, "y": off_y, "w": b["w"], "h": b["h"]},
            "sourceSize": {"w": max_w, "h": max_h},
        }

    # emit in a stable, human-friendly order rather than dict insertion order
    ordered_names = sorted(frames.keys())
    atlas = {
        "frames": {name: frames[name] for name in ordered_names},
        "meta": {
            "app": "tools/build_frog_atlas.py",
            "version": "1.0",
            "image": image_name,
            "format": "RGBA8888",
            "size": {"w": width, "h": height},
            "scale": "1",
        },
    }

    with open(out_path, "w") as f:
        json.dump(atlas, f, indent=2)
        f.write("\n")

    print(f"Wrote {out_path}: {len(frames)} frames, sourceSize {max_w}x{max_h}")


if __name__ == "__main__":
    build_atlas(SHEET_PATH, OUT_PATH, "frog_blue_spritesheet.png")
