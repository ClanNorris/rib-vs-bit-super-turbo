#!/usr/bin/env python3
"""
build_frog_mockup.py

Generates tools/mockups/frog_sprite_mockup.html -- a standalone, no-build-step
Phaser mockup for evaluating the frog-pack sprites in-engine before the
graphics-pipeline decision (CLAUDE.md open architectural decision #1).

Why assets are embedded as data: URIs instead of referenced by path:
Chrome treats file:// subresources as opaque origins. Images referenced by
relative path from a file:// page still *load*, but they taint the canvas,
and Phaser's WebGL renderer then throws a SecurityError uploading them as
textures. load.json() for the atlas fails outright. Embedding every asset as
a data: URI sidesteps all of it -- data: URIs don't taint -- so the generated
HTML genuinely does "just open in a browser" with no server. Total payload is
~25KB of assets, so inlining costs nothing.

This script only base64-encodes bytes that already exist on disk. No pack
image passes through any generative tooling, per the pack's license.

Usage:
    python3 build_frog_mockup.py
"""

import base64
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
PACK_DIR = REPO_ROOT / "assets" / "reference" / "frog-pack-1"
OUT_PATH = Path(__file__).resolve().parent / "frog_sprite_mockup.html"

COLORS = ["blue", "green", "red", "purple", "teal", "magenta"]
HATS = ["viking", "clown", "cowboy", "funnyglasses", "pirate", "tophat"]


def data_uri(path: Path, mime: str = "image/png") -> str:
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def build():
    assets = {"colors": {}, "hats": {}}

    for color in COLORS:
        assets["colors"][color] = data_uri(PACK_DIR / f"frog_{color}_spritesheet.png")

    for hat in HATS:
        assets["hats"][hat] = data_uri(PACK_DIR / "hats" / f"{hat}.png")

    atlas = json.loads((PACK_DIR / "frog_atlas.json").read_text())

    embedded = len(assets["colors"]) + len(assets["hats"]) + 1

    html = TEMPLATE
    html = html.replace("__ASSETS__", json.dumps(assets))
    html = html.replace("__ATLAS__", json.dumps(atlas))

    OUT_PATH.write_text(html, encoding="utf-8")

    size_kb = OUT_PATH.stat().st_size / 1024
    print(f"Wrote {OUT_PATH.relative_to(REPO_ROOT)}")
    print(f"  embedded assets: {embedded} "
          f"({len(assets['colors'])} color sheets, {len(assets['hats'])} hats, 1 atlas JSON)")
    print(f"  file size: {size_kb:.1f} KB")
    print("  open it directly in a browser -- no server needed")


TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Frog sprite mockup - Rib vs Bit: Super Turbo</title>
<script src="https://cdn.jsdelivr.net/npm/phaser@3.60.0/dist/phaser.min.js"></script>
<style>
  body {
    margin: 0;
    background: #0b1020;
    color: #e5e7eb;
    font: 13px/1.5 ui-monospace, Consolas, monospace;
  }
  #wrap { max-width: 760px; margin: 0 auto; padding: 12px; }
  h1 { font-size: 15px; margin: 0 0 4px; font-weight: 700; }
  .sub { color: #94a3b8; margin: 0 0 12px; }
  #controls {
    display: flex; flex-wrap: wrap; gap: 8px; align-items: center;
    background: #111827; border: 1px solid #1f2937; border-radius: 6px;
    padding: 8px; margin-bottom: 10px;
  }
  #controls > * { font: inherit; }
  button {
    background: #1f2937; color: #e5e7eb; border: 1px solid #374151;
    border-radius: 4px; padding: 4px 8px; cursor: pointer;
  }
  button.on { background: #2563eb; border-color: #3b82f6; }
  select, label { background: transparent; color: #e5e7eb; }
  select { background: #1f2937; border: 1px solid #374151; border-radius: 4px; padding: 3px; }
  .sep { width: 1px; align-self: stretch; background: #374151; }
  .hint { color: #64748b; }
  #game { line-height: 0; }
  #notes { color: #94a3b8; margin-top: 10px; }
  code { color: #fbbf24; }
</style>
</head>
<body>
<div id="wrap">
  <h1>Frog sprite mockup &mdash; graphics-pipeline evaluation</h1>
  <p class="sub">
    Throwaway evaluation tooling. Nothing here is wired into <code>src/</code>.
    Backdrop uses the real <code>theme.js</code> hex values at the real 48px tile size.
  </p>

  <div id="controls">
    <span>pose</span>
    <span id="poseBtns"></span>
    <div class="sep"></div>
    <label>color <select id="colorSel"></select></label>
    <div class="sep"></div>
    <label>hat <select id="hatSel"></select></label>
    <button id="hatToggle" class="on">hat: on</button>
    <div class="sep"></div>
    <button id="modeToggle">frames: grid</button>
    <div class="sep"></div>
    <button id="triggerBtn">&#9654; play once (then back to idle)</button>
    <div class="sep"></div>
    <span class="hint">keys: 1-6 pose &middot; C color &middot; H hat &middot; G frames &middot; SPACE play once</span>
  </div>

  <div id="game"></div>

  <div id="notes">
    <strong>frames: grid</strong> &mdash; uniform 32&times;32 cells, the way the pack was authored.
    Body and hat share identical cell geometry, so the hat needs no offset math.<br>
    <strong>frames: atlas</strong> &mdash; <code>frog_atlas.json</code>, which centers each frame's
    trimmed bbox in a shared 19&times;17 canvas. Watch the idle loop jitter and the jump lose its
    vertical rise: centering discards each frame's position within its cell, which is where this
    pack encodes the hop arc. The hat also detaches, because it is registered in cell space, not
    bbox space.<br>
    <strong>play once</strong> &mdash; the pose buttons/keys loop forever, which is a much harder,
    less forgiving test than how any of these poses would actually appear in-game (triggered once
    per move/action, not cycling in place). <code>movement.js</code> snaps player position with no
    tween at all, so a hop currently has to be sold entirely by the sprite playing once, not by a
    looping preview. Use this to judge jump (or any pose) as a single one-shot instead.
  </div>
</div>

<script>
// ---------------------------------------------------------------------------
// Tunables. The pack ships no timing data, so these frame rates are starting
// guesses -- hand-tune here.
// ---------------------------------------------------------------------------
const POSE_FPS = {
  idle: 8,
  idle_judging: 1,
  croak: 8,
  jump: 12,
  hurt_sitting: 8,
  hurt_jumping: 12,
};

// Should this pose play forward then reverse back through its own frames
// before stopping/looping, instead of hard-cutting from the last frame back
// to the first? jump only has crouch->airborne (2 frames) -- without yoyo it
// ends mid-air and cuts to idle. With yoyo it plays crouch->airborne->crouch,
// which reads as an actual landing. Single-frame poses ignore this (nothing
// to reverse through). Hand-tune per pose -- croak might read well yoyo'd
// too (inflate/deflate), untested.
const POSE_YOYO = {
  idle: false,
  idle_judging: false,
  croak: false,
  jump: true,
  hurt_sitting: false,
  hurt_jumping: false,
};

const SCALES = [2, 3, 4];
const TILE = 48;              // real tile size, server/shared/gameData.json
const CELL = 32;              // spritesheet cell size

// Real board colors, copied from src/config/theme.js (GAME_THEME.board).
const THEME = {
  topPads:     0x1d4ed8,
  river:       0x2563eb,
  safe:        0x166534,
  road:        0x374151,
  bottomStart: 0x7f1d1d,
};

// Pose -> grid frame indices. Cell index = row*8 + col in the 8x4 sheet.
// Classification comes from tools/build_frog_atlas.py.
const POSES = {
  idle:         [0, 1, 2, 4, 5, 8, 10, 12, 20, 28],
  idle_judging: [16],
  croak:        [9, 17, 25],
  jump:         [18, 26],
  hurt_sitting: [3, 19, 27],
  hurt_jumping: [11],
};

// Matching atlas frame names, same order, so the two modes are comparable.
const POSE_FRAME_NAMES = {
  idle:         ['idle_0','idle_1','idle_2','idle_3','idle_4','idle_5','idle_6','idle_7','idle_8','idle_9'],
  idle_judging: ['idle_judging_0'],
  croak:        ['croak_0','croak_1','croak_2'],
  jump:         ['jump_0','jump_1'],
  hurt_sitting: ['hurt_sitting_0','hurt_sitting_1','hurt_sitting_2'],
  hurt_jumping: ['hurt_jumping_0'],
};

const POSE_ORDER = ['idle', 'idle_judging', 'croak', 'jump', 'hurt_sitting', 'hurt_jumping'];
const COLORS = ['blue', 'green', 'red', 'purple', 'teal', 'magenta'];
const HATS = ['viking', 'clown', 'cowboy', 'funnyglasses', 'pirate', 'tophat'];

const ASSETS = __ASSETS__;
const ATLAS_JSON = __ATLAS__;

// atlas frame name -> grid index, so the hat can still track in atlas mode.
const NAME_TO_INDEX = {};
POSE_ORDER.forEach(p => {
  POSE_FRAME_NAMES[p].forEach((name, i) => { NAME_TO_INDEX[name] = POSES[p][i]; });
});

// ---------------------------------------------------------------------------
// Board bands, mirroring the real row layout (river 2-5, safe 6-7, road 8-11).
// ---------------------------------------------------------------------------
const BANDS = [
  { key: 'topPads',     rows: 1, color: THEME.topPads,     label: null },
  { key: 'river',       rows: 4, color: THEME.river,       label: 'RIVER' },
  { key: 'safe',        rows: 2, color: THEME.safe,        label: 'SAFE' },
  { key: 'road',        rows: 4, color: THEME.road,        label: 'ROAD' },
  { key: 'bottomStart', rows: 1, color: THEME.bottomStart, label: null },
];

const GAME_W = 15 * TILE;                                          // 720, real board width
const GAME_H = BANDS.reduce((a, b) => a + b.rows, 0) * TILE;       // 576

// Terrains that get a row of frogs, with the y of the ground line they stand on.
function bandBottom(key) {
  let y = 0;
  for (const b of BANDS) { y += b.rows * TILE; if (b.key === key) return y; }
  return y;
}
const ROWS = [
  { terrain: 'river', groundY: bandBottom('river') },
  { terrain: 'safe',  groundY: bandBottom('safe')  },
  { terrain: 'road',  groundY: bandBottom('road')  },
];

// ---------------------------------------------------------------------------
// State
// ---------------------------------------------------------------------------
const state = {
  pose: 'idle',
  color: 'blue',
  hat: 'viking',
  hatOn: true,
  mode: 'grid',   // 'grid' | 'atlas'
};

let pairs = [];   // { body, hat, scale, terrain }
let readout = null;

class MockupScene extends Phaser.Scene {
  // Textures are registered directly from pre-decoded <img> elements rather
  // than through this.load.*. Phaser's loader hard-refuses data: URIs
  // ("Local data URIs are not supported"), but the texture manager accepts an
  // HTMLImageElement happily -- and an image decoded from a data: URI doesn't
  // taint the canvas, so WebGL can still upload it.
  registerTextures() {
    COLORS.forEach(c => {
      this.textures.addSpriteSheet('grid_' + c, IMGS.colors[c], { frameWidth: CELL, frameHeight: CELL });
      // Same atlas JSON for every color -- all six sheets are pixel-position
      // identical, only the fill hue differs. Deep-copied because Phaser
      // mutates the data it is handed.
      this.textures.addAtlas('atlas_' + c, IMGS.colors[c], JSON.parse(JSON.stringify(ATLAS_JSON)));
    });
    HATS.forEach(h => {
      this.textures.addSpriteSheet('hat_' + h, IMGS.hats[h], { frameWidth: CELL, frameHeight: CELL });
    });
  }

  create() {
    this.registerTextures();
    this.drawBoard();

    // Animations: one per color per pose per mode.
    COLORS.forEach(c => {
      POSE_ORDER.forEach(p => {
        this.anims.create({
          key: `grid_${c}_${p}`,
          frames: POSES[p].map(i => ({ key: 'grid_' + c, frame: i })),
          frameRate: POSE_FPS[p],
          repeat: -1,
          yoyo: POSE_YOYO[p],
        });
        this.anims.create({
          key: `atlas_${c}_${p}`,
          frames: POSE_FRAME_NAMES[p].map(n => ({ key: 'atlas_' + c, frame: n })),
          frameRate: POSE_FPS[p],
          repeat: -1,
          yoyo: POSE_YOYO[p],
        });
        // "_once" variants: identical frames, repeat: 0. Separate anim keys
        // rather than overriding repeat at play-time, since that's the most
        // broadly-compatible way to get one-shot playback across Phaser
        // versions. Used by triggerOnce() below to test a pose the way it'd
        // actually appear in-game -- played once, not looped in place.
        // yoyo + repeat:0 plays forward through the frames once, then
        // reverse once, then stops -- e.g. jump's crouch->airborne becomes
        // crouch->airborne->crouch, an actual landing instead of a cut.
        this.anims.create({
          key: `grid_${c}_${p}_once`,
          frames: POSES[p].map(i => ({ key: 'grid_' + c, frame: i })),
          frameRate: POSE_FPS[p],
          repeat: 0,
          yoyo: POSE_YOYO[p],
        });
        this.anims.create({
          key: `atlas_${c}_${p}_once`,
          frames: POSE_FRAME_NAMES[p].map(n => ({ key: 'atlas_' + c, frame: n })),
          frameRate: POSE_FPS[p],
          repeat: 0,
          yoyo: POSE_YOYO[p],
        });
      });
    });

    // One body+hat pair per terrain row per scale.
    const colX = SCALES.map((_, i) => GAME_W * (i + 1) / (SCALES.length + 1));

    ROWS.forEach(row => {
      SCALES.forEach((scale, i) => {
        const x = colX[i];
        const y = row.groundY;

        // origin (0.5, 1): anchor the bottom of the 32px cell to the ground
        // line, so feet land on a tile boundary. Body and hat share the origin
        // and the cell geometry, so they stay locked together at any scale.
        const body = this.add.sprite(x, y, 'grid_' + state.color).setOrigin(0.5, 1).setScale(scale).setDepth(10);
        const hat = this.add.sprite(x, y, 'hat_' + state.hat).setOrigin(0.5, 1).setScale(scale).setDepth(11);

        // When a "_once" playback finishes, drop back to idle -- mirrors how
        // a hop/croak/hurt would actually resolve in-game: momentary, then
        // back to resting. Guards on key suffix so the normal looping anims
        // (which never fire 'animationcomplete' since they never stop) are
        // unaffected.
        body.on('animationcomplete', (anim) => {
          if (!anim.key.endsWith('_once')) return;
          const prefix = state.mode === 'grid' ? 'grid' : 'atlas';
          body.play(`${prefix}_${state.color}_idle`, true);
        });

        pairs.push({ body, hat, scale, terrain: row.terrain });
      });
    });

    // Scale labels under the bottom row.
    SCALES.forEach((scale, i) => {
      this.add.text(colX[i], GAME_H - 34, scale + '×', {
        font: 'bold 13px monospace', color: '#e5e7eb',
      }).setOrigin(0.5, 0).setDepth(30);
    });

    readout = this.add.text(8, 8, '', {
      font: '12px monospace', color: '#ffffff',
      backgroundColor: '#000000cc', padding: { x: 6, y: 4 },
    }).setDepth(40);

    this.bindKeys();
    applyState();
  }

  drawBoard() {
    const g = this.add.graphics().setDepth(0);
    let y = 0;
    BANDS.forEach(band => {
      const h = band.rows * TILE;
      g.fillStyle(band.color, 1).fillRect(0, y, GAME_W, h);
      if (band.label) {
        this.add.text(6, y + 4, band.label, {
          font: '10px monospace', color: '#ffffff66',
        }).setDepth(1);
      }
      y += h;
    });

    // 48px tile grid, so sprite-vs-tile scale is judgeable at a glance.
    const grid = this.add.graphics().setDepth(2);
    grid.lineStyle(1, 0xffffff, 0.10);
    for (let x = 0; x <= GAME_W; x += TILE) { grid.lineBetween(x, 0, x, GAME_H); }
    for (let yy = 0; yy <= GAME_H; yy += TILE) { grid.lineBetween(0, yy, GAME_W, yy); }
  }

  bindKeys() {
    this.input.keyboard.on('keydown', ev => {
      const k = ev.key.toLowerCase();
      const n = parseInt(ev.key, 10);
      if (n >= 1 && n <= POSE_ORDER.length) {
        state.pose = POSE_ORDER[n - 1];
        applyState();
      } else if (k === 'c') {
        state.color = COLORS[(COLORS.indexOf(state.color) + 1) % COLORS.length];
        applyState();
      } else if (k === 'h') {
        state.hatOn = !state.hatOn;
        applyState();
      } else if (k === 'g') {
        state.mode = state.mode === 'grid' ? 'atlas' : 'grid';
        applyState();
      } else if (k === ' ') {
        ev.preventDefault();  // stop space from scrolling the page
        triggerOnce();
      }
    });
  }

  update() {
    // Re-sync the hat every tick rather than once at setup. If the hat ever
    // failed to track an animating body, this is where it would show.
    pairs.forEach(({ body, hat }) => {
      if (!hat.visible) return;
      const f = body.frame.name;
      const index = (state.mode === 'atlas') ? NAME_TO_INDEX[f] : f;
      if (index !== undefined) hat.setFrame(index);
    });
  }
}

function applyState() {
  const animPrefix = state.mode === 'grid' ? 'grid' : 'atlas';

  pairs.forEach(({ body, hat }) => {
    body.setTexture(state.mode === 'grid' ? 'grid_' + state.color : 'atlas_' + state.color);
    body.play(`${animPrefix}_${state.color}_${state.pose}`, true);
    hat.setTexture('hat_' + state.hat);
    hat.setVisible(state.hatOn);
  });

  if (readout) {
    const n = POSES[state.pose].length;
    readout.setText(
      `pose ${state.pose} (${n} frame${n === 1 ? '' : 's'} @ ${POSE_FPS[state.pose]}fps` +
      `${POSE_YOYO[state.pose] ? ', yoyo' : ''})   ` +
      `color ${state.color}   hat ${state.hatOn ? state.hat : 'off'}   frames ${state.mode}` +
      (state.mode === 'atlas' ? '\nATLAS MODE: centered frames - expect jitter + detached hat' : '')
    );
  }

  syncUI();
}

// Plays the currently-selected pose once on every pair, then each body drops
// back to idle on its own via the animationcomplete listener set up in
// create(). This is the fairer test for a momentary pose like jump: how it
// reads triggered a single time, not cycling in place forever.
function triggerOnce() {
  const prefix = state.mode === 'grid' ? 'grid' : 'atlas';
  pairs.forEach(({ body }) => {
    body.play(`${prefix}_${state.color}_${state.pose}_once`, true);
  });
}

// ---------------------------------------------------------------------------
// HTML controls
// ---------------------------------------------------------------------------
const poseBtns = document.getElementById('poseBtns');
POSE_ORDER.forEach((p, i) => {
  const b = document.createElement('button');
  b.textContent = `${i + 1} ${p}`;
  b.dataset.pose = p;
  b.onclick = () => { state.pose = p; applyState(); };
  poseBtns.appendChild(b);
});

const colorSel = document.getElementById('colorSel');
COLORS.forEach(c => colorSel.add(new Option(c, c)));
colorSel.onchange = () => { state.color = colorSel.value; applyState(); };

const hatSel = document.getElementById('hatSel');
HATS.forEach(h => hatSel.add(new Option(h, h)));
hatSel.onchange = () => { state.hat = hatSel.value; applyState(); };

const hatToggle = document.getElementById('hatToggle');
hatToggle.onclick = () => { state.hatOn = !state.hatOn; applyState(); };

const modeToggle = document.getElementById('modeToggle');
modeToggle.onclick = () => {
  state.mode = state.mode === 'grid' ? 'atlas' : 'grid';
  applyState();
};

const triggerBtn = document.getElementById('triggerBtn');
triggerBtn.onclick = () => triggerOnce();

function syncUI() {
  [...poseBtns.children].forEach(b => b.classList.toggle('on', b.dataset.pose === state.pose));
  colorSel.value = state.color;
  hatSel.value = state.hat;
  hatToggle.textContent = 'hat: ' + (state.hatOn ? 'on' : 'off');
  hatToggle.classList.toggle('on', state.hatOn);
  modeToggle.textContent = 'frames: ' + state.mode;
  modeToggle.classList.toggle('on', state.mode === 'atlas');
}

// ---------------------------------------------------------------------------
// Boot: decode every embedded asset into an <img> first, then start Phaser.
// ---------------------------------------------------------------------------
const IMGS = { colors: {}, hats: {} };

function loadImage(src) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => resolve(img);
    img.onerror = () => reject(new Error('failed to decode embedded asset'));
    img.src = src;
  });
}

Promise.all([
  ...COLORS.map(c => loadImage(ASSETS.colors[c]).then(img => { IMGS.colors[c] = img; })),
  ...HATS.map(h => loadImage(ASSETS.hats[h]).then(img => { IMGS.hats[h] = img; })),
]).then(() => {
  new Phaser.Game({
    type: Phaser.AUTO,
    parent: 'game',
    width: GAME_W,
    height: GAME_H,
    backgroundColor: '#0b1020',
    pixelArt: true,      // the point of the exercise: no smoothing on upscale
    scene: MockupScene,
  });
}).catch(err => {
  document.getElementById('game').textContent = 'Asset decode failed: ' + err.message;
});
</script>
</body>
</html>
"""


if __name__ == "__main__":
    build()
