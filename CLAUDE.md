# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

**Rib vs Bit: Super Turbo** — the next edition of Rib vs Bit, a 1v1 browser Frogger game built with [Phaser 3.60.0](https://phaser.io/) and Vite. Two frog characters race across a shared board of river and road lanes to capture lily pads and score points.

This repo is a **fork of the original Rib vs Bit** (`github.com/ClanNorris/rib-vs-bit`), cloned with full git history. It is a separate repo, separate Netlify site, and separate Railway service — the original stays live and untouched. Super Turbo is free to diverge; there is no requirement to keep the two codebases in sync going forward.

> **Everything below this line was inherited from the original repo's CLAUDE.md, then corrected against the actual fork-point commit.** The original version of this doc was drafted from a project knowledge base snapshotted at the July 8, 2026 board-redesign session — but the repo kept moving after that (a Vitest test suite, a mid-match reconnect/hardening pass, and a roaming-flies feature all landed afterward), and the actual fork point sits after all of it. Sections below have been corrected to match; anything still marked ⚠️ is expected to go stale as Super Turbo's scope lands — update it when the corresponding work happens, don't trust it blindly once that work starts.

## What's Changing in Super Turbo

Scope as defined at kickoff (July 29, 2026):

- **16-bit visual overhaul** — art direction moves toward a 16-bit look. ⚠️ Likely means a shift from procedural `Graphics`-drawn shapes to real sprite sheets/texture atlases — see "Open architectural decisions" below. This is the single biggest structural change in this edition.
- **16-bit audio overhaul** — sound moves toward a 16-bit chiptune character. ⚠️ Likely means a shift from synthesized Web Audio tones to real audio files — see "Open architectural decisions" below.
- **Selectable character skins** — new characters, cosmetic only, picked at a pre-match character-select screen. Doesn't change gameplay/hitboxes, just presentation.
- **New hazard types** — additional Frogger-style hazards beyond the current log/shortLog/turtle/car/sportsCar/truck/cyberTruck set. Should follow the existing hitbox-rectangle + decorative-Container pattern (see "Entities" below) unless the sprite-sheet pivot changes that pattern.
- **Best of N match format** — select a match length (best of 3 / 5 / etc.) instead of the current single-round-to-3 structure. Needs a match-level win counter layered on top of the existing round-level scoring in `roundGate`/`scoring.js`.
- **Win count tracking** — persistent tally across a Best-of series, displayed in HUD.
- Additional scope TBD — Eric's own phrasing at kickoff was "anything else that I can think of," so treat this list as a floor, not a ceiling.

## Open architectural decisions

These two need answers before the corresponding Code sessions start. Both are bigger than they sound because the current engine was deliberately built *without* asset files of either kind.

1. **Graphics pipeline.** Current game has zero sprite sheets — frogs, hazards, and lily pads are all `Graphics`/`Container`-built shapes (see "Entities" below). Going 16-bit almost certainly means introducing a real texture atlas and sprite-based rendering for at least the character (to support skins) and possibly hazards. Decide: full sprite conversion, or procedural shapes redrawn in a 16-bit palette/style. This determines whether "Entities" below is still accurate once work starts.
2. **Audio pipeline.** Current game has zero audio files — everything is synthesized in code via Phaser's own `AudioContext` (see "Known audio quirk" below). Real 16-bit chiptune audio means loading actual files through Phaser's sound manager, a different system than what's there today. Decide: real audio files, or synthesized tones re-tuned to sound more chiptune-like. This determines whether the audio section below is still accurate once work starts.

## Commands

```bash
npm run dev         # start Vite dev server (hot reload)
npm run build       # production build → dist/
npm run preview     # serve the production build locally
npm test            # run the vitest suite once
npm run test:watch  # vitest in watch mode
```

A vitest suite exists (`test/`), covering server tick logic (`gameRoom.tick.test.js`), room lifecycle and mid-match reconnect (`gameRoom.lifecycle.test.js`), WebSocket hardening — origin allowlist, room-ID validation, heartbeat sweep, input-queue cap (`server.hardening.test.js`, `server.integration.test.js`) — and client/server shared-config parity (`parity.test.js`). See `code-review-2026-07-13.md` at the repo root for the review that prompted most of this.

## Architecture (inherited from Rib vs Bit at fork time)

### Entry point and single scene

`src/main.js` bootstraps Phaser with one scene: `MainScene`. Canvas is 720×720 (desktop) or 720×1031 (mobile) — `GAME_WIDTH`/`GAME_HEIGHT` are derived (`COLS`/`ROWS * TILE_SIZE`) in `src/config/constants.js`, but the canvas dimensions in `main.js` are separate literals and do **not** auto-update if `ROWS`/`COLS` change again; confirm they still match after any future grid resize. Everything lives in `MainScene` — there is no scene switching, only `scene.restart()` for rematches. ⚠️ A character-select screen for skins and a Best-of-N selector will likely need their own scene(s) or an overlay/menu system — this "one scene" model may not survive Super Turbo unchanged.

### Board layout (`src/config/constants.js`)

A 15×15 tile grid (48px tiles). Rows are named constants in `ROW`:

| Row | Name |
|-----|------|
| 0 | TOP_PADS (Bit's scoring pads) |
| 1 | TOP_START (Bit spawn) |
| 2–5 | River lanes (4 lanes: log, log, shortLog, turtle — see `lanes.js` for the current per-row assignment) |
| 6–7 | Safe zone (`SAFE_1`, `SAFE_2`) |
| 8–11 | Road lanes (car/sportsCar/truck/cyberTruck — see "Vehicle skin alternation" under Multiplayer below) |
| 12 | BOTTOM_START (Rib spawn) |
| 13 | BOTTOM_PADS (Rib's scoring pads) |
| 14 | HUD row |

`ROW.SAFE` (aliased to 6) is dead code left over from before the safe zone was widened to two rows — zero consumers, safe to delete whenever, not urgent.

### Config files (`src/config/`)

- **`constants.js`** — tile size, grid dimensions, ROW map
- **`gameTuning.js`** — all gameplay numbers (speeds, cooldowns, scoring thresholds, FX params). Edit this to tune balance.
- **`lanes.js`** — lane definitions (river: log/shortLog/turtle; road: car/sportsCar/truck/cyberTruck) with spawn templates and speed variance logic. `createMatchLanePlan()` is called once per match. ⚠️ New hazard types get added here.
- **`theme.js`** — all colors/hex values for board, objects, and text. ⚠️ First file to touch for the 16-bit palette shift.

### Systems pattern

Every system is a factory function `createXxxSystem(scene, options)` returning a plain object with methods (no classes). All systems are created in `MainScene.create()` and destroyed in `handleSceneShutdown()`. Systems call each other through callbacks passed at construction time — they don't import each other directly.

Key systems:

| System | File | Role |
|--------|------|------|
| `roundGate` | `systems/roundGate.js` | Phase state machine: `menu → countdown → live → scorePause → gameOver`. Controls which subsystems are active each frame. ⚠️ Best-of-N needs a match-level phase layered above this. |
| `laneSystem` | `systems/laneSystem.js` | Moves platforms and vehicles each frame; handles wrap-around and turtle bob animation. Also drives the generic host/offsetX sync for every hazard decoration (logs, cars, trucks, etc.) — turtle was the original template, all other hazard types now follow the same sync mechanism. New hazards should follow this same pattern. |
| `platformSupport` | `systems/platformSupport.js` | Determines if a player is standing on a platform (river only). |
| `collision` | `systems/collision.js` | Checks traffic hits (road) and water falls (river). Calls `playerDeath` on hit. |
| `movement` | `systems/movement.js` | Tile-based player moves + platform carry drift. |
| `abilities` | `systems/abilities.js` | Tongue attack — pulls a hit opponent 1 tile toward the attacker (range up to 3 tiles). `applyTongueHit` handles the networked hit reaction (pop/tint + 150ms pull tween). |
| `actionEffects` | `systems/actionEffects.js` | Tongue *visuals*. Owns the depth-10 tongue line (`drawTongue`) and the depth-20 mouth-flick (`playTongueAnimation`). Exposes `update()` (called every frame from `MainScene.update()`) which drift-tracks both visuals to the live frog position. |
| `scoring` | `systems/scoring.js` | Detects lily pad captures, fires `onScore`/`onRegularPoint`/`onWin`. ⚠️ Needs a match-win-count layer for Best-of-N. |
| `roundFlow` | `systems/roundFlow.js` | Orchestrates the pause-zoom-banner sequence after a point. |
| `playerState` / `playerDeath` / `playerLifecycle` | `systems/player*.js` | State machine (ALIVE → DYING → RESPAWNING → INVULNERABLE → ALIVE) + respawn logic. |
| `audio` | `systems/audio.js` | Web Audio API tones synthesized in code (no audio files). Uses Phaser's own `scene.sys.game.sound.context` (via `getCtx()`), which survives `scene.restart()`. Never create a separate `AudioContext` — see the mobile-unlock note below. ⚠️ Pending audio-pipeline decision above. |
| `announcer` | `systems/announcer.js` | Score banners and center-screen callouts. |
| `hud` | `systems/hud.js` | Score display, messages in the HUD row. ⚠️ Needs match win-count display for Best-of-N. |
| `touchControls` | `systems/touchControls.js` | On-screen D-pad on mobile. Injected at the first `GO!`; not present during the first countdown. Not torn down on round reset — persists visibly (but inert, inputs gated) through the inter-round countdown. Known minor cosmetic issue, consciously not fixed upstream. |
| `debugOverlay` | `systems/debugOverlay.js` | Toggle with F3 — shows lane plan, player state, phase info. |
| `effects` | `systems/effects.js` | Generic tracked visual-effects helper (e.g. `spawnImpact()` — the impact-ring/spark used for the fly-eat pickup, see "Flies" below). Distinct from `actionEffects` (tongue-specific visuals) and `playerFeedback` (player-body reactions) below — three separate systems, don't conflate them. ⚠️ Not in the original snapshot this doc was drafted from. |
| `intro` | `systems/intro.js` | Round-intro staging sequence, wired to `audio`/`announcer` callbacks. ⚠️ Not in the original snapshot this doc was drafted from. |
| `playerFeedback` | `systems/playerFeedback.js` | Player pop/shake/tint reactions (hit, death, etc.). ⚠️ Not in the original snapshot this doc was drafted from — cross-check against `abilities.js`'s `applyTongueHit` description above, which may now delegate here rather than doing this inline. |

### Entities

- `src/entities/frogFactory.js` — `createPlayer()` builds a Phaser Container with circles/rectangles (no sprite sheets). Returns a plain object with `{ sprite, body, shadow, col, row, state, controls, ... }`. ⚠️ First file to touch for sprite-based character skins, pending the graphics-pipeline decision.
- `src/entities/platformFactory.js` — `createLilyPad()`, `createTurtleDecoration()`, `createBushCluster()`, `createLogDecoration()`, `createCarDecoration()`, `createSportsCarDecoration()`, `createTruckDecoration()`, `createCyberTruckDecoration()`. All hazard decoration factories follow the turtle-decoration pattern: an invisible hitbox rectangle (physics/collision unchanged) plus a separate decorative Container synced by `laneSystem.js`. Lily pads are built via `scene.add.graphics()`-based notched shapes rather than `scene.add.ellipse()` — deliberately, to avoid the Polygon origin bug below.
- `src/builders/worldBuilder.js` — `buildWorld()` draws the board background and populates `platforms`, `vehicles`, `platformDecorations`, `bluePads`, `redPads` arrays. Called once per round start.

**Gotcha:** `Phaser.GameObjects.Polygon`'s default origin does not correctly center point sets defined symmetrically around `(0,0)` — `GetAABB` tracks the true `minX`/`minY`, but `updateDisplayOrigin()` only uses `width`/`height`, discarding where the box starts, so the rendered shape lands offset by `-0.5*width, -0.5*height`. This affects `sportsCar`/`cyberTruck` (both use `scene.add.polygon`). Plain `rectangle`/`circle` objects don't have this quirk. Any future polygon-based decoration (including new hazards) must define points in `0..width, 0..height` space, not `-half..+half`. **This bug is still real even if the graphics pipeline moves to sprites for characters** — anything still built with `add.polygon` will hit it.

### Flies (roaming pickup, speed buff)

⚠️ Not in the original snapshot this doc was drafted from — landed via `Add roaming flies with 2x speed-boost buff`, after the July 8 board-redesign session. Structurally different from every hazard described above, worth reading closely before adding new hazards or pickups.

- **Server-owned, pixel-space, not tile/lane-based.** Unlike every hazard above, flies aren't slotted into a `ROW` or a lane. `GameRoom.js` spawns `FLY.count` (3) of them at random positions and moves them each tick with a bouncing random-walk: random heading, direction flips at the board bounds, re-heads at a random interval between `turnIntervalMinMs`/`turnIntervalMaxMs`. Raw x/y rides in the tick payload, no tile snapping.
- **Client reconciliation is id-keyed**, not lane-synced. `MainScene.js` keeps a `flies` Map (`fly0`, `fly1`, `fly2`, ...): a new id spawns a sprite via `createFly()` in `platformFactory.js`, an existing id snaps to the authoritative x/y, and an id the server stops reporting gets destroyed locally. Flies never respawn once eaten, so a fly disappearing always means "eaten," never desync.
- **Eaten via tongue, not movement.** `_tryTongue` in `GameRoom.js` checks for any fly within `FLY.tongueHitHalfWidthPx` of the attacker's facing ray — independent of, and in addition to, the normal opponent-hit check in that same tongue flick. Eating ≥1 fly grants/refreshes a `speedBuffUntil` timestamp on the attacker.
- **Buff effect:** while `Date.now() < speedBuffUntil`, the player's effective move cooldown is multiplied by `FLY.buffMoveCooldownFactor` (0.5, i.e. 2x move speed) until `FLY.buffDurationMs` (5s) elapses. The client mirrors this off the same timestamp to gate its own move-cooldown check — `gameTuning.js` calls out `buffMoveCooldownFactor` specifically as "the ONE shared value the client actually gates on," everything else about flies is server-owned.
- **Config lives once**, in `server/shared/gameData.json` (`fly: { count, minSpeedPx, maxSpeedPx, turnIntervalMinMs/MaxMs, buffDurationMs, buffMoveCooldownFactor, tongueHitHalfWidthPx }`), imported verbatim by both `server/constants.js` (as `FLY`) and `src/config/gameTuning.js` (as `fly`). This single-source pattern is **not** yet used by the lane/pad config elsewhere in the codebase — worth using as the template if that older duplication gap ever gets fixed.
- **Visual:** `createFly()` builds a small wing/body/head Container, rendered above any frog it overlaps. Eating one fires `effects.js`'s `spawnImpact()` at the fly's last position, and the attacker gets a rainbow hue-cycle "invincibility-star" visual on its sprite for the buff's duration (see `frogFactory.js`).

### Tongue attack visuals

The tongue attack has **three distinct visuals** — keep them separate when debugging (conflating them caused significant confusion upstream):

1. **Tongue line** — `drawTongue` in `actionEffects.js`, `tongueGfxRed`/`tongueGfxBlue` graphics at **depth 10**. The primary reach/length indicator.
2. **Mouth-flick** — `playTongueAnimation` in `actionEffects.js`, `mouthGfx` (teeth) + accent `tongueRect` at **depth ~19-20**. A short 250ms shoot-out/retract. `TONGUE_LENGTH` is a **20px accent** — deliberately short so the depth-10 line carries all reach/length information.
3. **Hit reaction** — `applyTongueHit` in `abilities.js`: defender pop/tint + 150ms pull tween.

**Drift-tracking:** both the line and the mouth follow the frog during platform drift, via `actionEffects.update()` (called each frame from `MainScene.update()`). Retrack is **position-only** — orientation is set once at fire time and not re-synced.

**Truncate-at-hit (network):** the tongue draws to the *actual* target, not full range. The server's `onTongueHit` truncates authoritatively via `truncateTongue`, locking length as `|hit − pull| + 1` (drift-proof).

### Player controls

Controls are **not color-locked** in actual network play — verify against `handlePlayerInput()` in `MainScene.js` if in doubt. In the network branch (the only reachable mode in current deployment):

- **Move:** WASD *or* Arrow keys — either works, regardless of assigned color.
- **Fire tongue:** F *or* Enter *or* Right Ctrl — any of the three works, regardless of assigned color.

`player.controls` IS color-locked, but that assignment is only read in the **local same-keyboard multiplayer** branch, which is confirmed unreachable in the current deployed setup.

### Round gate phases

The `update()` loop in `MainScene` gates all subsystems through `roundGate`:
- `isWorldRunning()` — lanes move
- `isInputEnabled()` — keyboard/touch accepted
- `isCarryEnabled()` — platform drift applied to players
- `areHazardsEnabled(now)` — collision checked (delayed by `goHazardGraceMs` after GO)
- `isScoringEnabled()` — lily pad capture checked

⚠️ Best-of-N will likely need a phase or wrapper state above this (e.g. `matchIntermission`) between rounds within a series.

### Lane randomization

Each match, `createMatchLanePlan()` picks one of three spawn templates per lane (A/B/C) and applies a speed multiplier within configured variance bounds. The debug summary string (visible with F3) encodes the full plan using each lane's actual row number.

## Multiplayer

Online play uses a server-authoritative WebSocket architecture.

- **Backend:** `server/index.js` (room management), `server/GameRoom.js` (20 tick/sec game loop), `server/constants.js` (shared values)
- **Client:** `src/systems/network.js` — WebSocket wrapper
- **Room joining:** `?room=abc123` query param
- **Deployment:** Backend on Railway (root directory set to `server`), frontend on Netlify (base directory repo root, build command `npm run build`, publish directory `dist`). ⚠️ **This repo needs its own Railway service and Netlify site** — do not point at the original project's infra.
- **`_connectNetwork()` in `MainScene.js`** reads `import.meta.env.VITE_WS_URL` first, falling back to local dev proxy. Production requires `VITE_WS_URL` set as a Netlify build-time env var pointing at this repo's own Railway `wss://` domain — **must not be marked "secret"** in Netlify, since Vite inlines it into the public JS bundle.
- **Do not run laneSystem or collision client-side during online play** — server is the only authority.

### Server hardening and reconnect (⚠️ not in the original snapshot this doc was drafted from)

`code-review-2026-07-13.md` (committed at the repo root) is a principal-engineer review of the original repo, done after the July 8 board-redesign session. Read it before making non-trivial changes to `server/`. Follow-up commits addressed a chunk of its findings, using its own priority numbering:

- Mid-match disconnect/reconnect with server-side resync (P2).
- WebSocket hardening: Origin allowlist, room-ID shape validation, heartbeat/ping-pong sweep for dead sockets, input-queue cap, rate limiting, payload-size cap, `/health` endpoint (P3).
- Client authority, shared config data, hygiene, and fairness fixes (P4–P7) — includes moving hand-copied game data toward the single-source `gameData.json` pattern the "Flies" section above describes.

**This doc has not been checked line-by-line against every finding in that review.** Treat the review file itself as the source of truth for what's fixed vs. still open — don't assume a finding is resolved just because a later commit references its priority number. Worth a dedicated pass before Super Turbo does any deep networking work.

### Server tick model

- **20 ticks/sec = 50ms per tick.** Player sprite positions are **snapped on each tick, never interpolated**. There is no client-side smoothing; `applyPlatformCarry` is gated off in network mode.
- **Player IDs are literally `'red'` / `'blue'`.** ⚠️ Character skins are cosmetic only — don't let skin selection leak into the `red`/`blue` id system, keep them as separate concerns (id for game logic, skin for rendering).
- **Opponent-triggered effects (audio + visual) need direct local calls, not gating behind `localPlayerId`.**

### Lane-plan broadcast (`vehicleSkins`)

Road lanes each have a primary vehicle type plus an occasional alt skin (25% chance per spawn, capped at 2 per lane), resolved **server-side** in `GameRoom.js`'s `materializeLane()`/`rollVehicleSkins()` — deliberately not rolled independently per client, so both players always see the identical skin on the identical vehicle. **Character skin selection should follow this same server-resolves-and-broadcasts pattern**: whatever skin a player picks pre-match needs to be broadcast, not locally inferred, or the two clients could render different skins for the same player.

### tongueHit broadcast

On a confirmed tongue hit, `server/GameRoom.js` `_tryTongue` broadcasts `tongueHit` with `pullCol`/`pullRow` (pull destination), `hitCol`/`hitRow` (actual snag tile, used to truncate the visual), and `attackerFacing`.

### Known audio quirk

Web Audio API mobile unlock uses Phaser's own `scene.sys.game.sound.context` — do not create a separate `AudioContext` singleton or mobile unlock will break. iOS Safari does not resume the AudioContext without a user gesture (proven on-device). ⚠️ If the audio-pipeline decision moves to real files, this note still applies to Phaser's sound manager setup — the mobile-unlock-needs-a-user-gesture constraint doesn't go away just because the audio source changes.
