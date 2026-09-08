# Rib vs Bit: Super Turbo — Project Status Doc

**Last active:** July 29, 2026 (kickoff)

---

## What It Is

The next edition of Rib vs Bit — same core 1v1 Frogger-style PvP loop (two frogs, capture the opponent's lily pads), rebuilt with a 16-bit visual and audio identity, selectable character skins, new hazards, and a Best-of-N match format. Named after the Street Fighter II → Super Street Fighter II Turbo jump: same game at its core, meaningfully bigger edition.

**This is a fork, not a from-scratch build.** Forked from the original Rib vs Bit repo (`github.com/ClanNorris/rib-vs-bit`) at the point where the board-redesign session shipped (July 8, 2026), with full git history preserved. The original repo, Netlify site, and Railway service stay live and untouched — this project has its own repo and its own deployment infrastructure, and is free to diverge from the original going forward.

---

## Stack

| Layer | Tech | Host |
|---|---|---|
| Frontend | Phaser 3.60.0 (pinned, not `^`) + Vite | Netlify (**new site, separate from original**) |
| Backend | Node.js + `ws` (raw WebSockets) | Railway (**new service, separate from original**) |
| Repo | *TBD — new GitHub repo, forked with history from `ClanNorris/rib-vs-bit`* | GitHub |

**Dev launch (two terminals) — same pattern as the original:**
- Vite: `npm run dev` in project root
- Server: `npm run dev` in `server/` → `node --watch index.js`
- Vite proxies `/ws` → local WS server

**Testing setup (carried forward):** two Chrome windows (normal + device-emulation) for both client perspectives with console access. Physical device pass reserved for final verification of anything audio-, touch-, or canvas-sizing-specific.

---

## Session Start Checklist (mandatory — carried forward from Rib vs Bit)

1. Read `CLAUDE.md` and this file before doing anything else.
2. Code edits go through Claude Code as **targeted before/after snippets** — never full-file rewrites.
3. Claude (technical lead) drafts Code prompts and reviews Code's plans before Eric approves execution. Verify the **mechanism**, not the plausible story. Instrument first when the mechanism is unclear.
4. **Verify applied blocks, not diff summaries.** Most reliable check: Eric uploads/pastes the post-edit file so Claude verifies against raw source.
5. Set up a ClickUp list for Super Turbo (separate from the original's main list) once repo/infra exist. Confirm task ID before every comment/update.

---

## Current State — Kickoff (July 29, 2026)

**Status: repo fork confirmed done (`origin` points at `ClanNorris/rib-vs-bit-super-turbo`, separate from the original). Graphics pipeline decision still open, but candidate prep work is well underway — see 2026-08-08 entry below. Audio pipeline decision untouched.**

### Decided

- Fork strategy: `git clone` with full history → new GitHub repo → new Netlify site → new Railway service. No shared repo/branch with the original; divergence is fine going forward. **Repo half of this is confirmed done** — git remote check on 2026-08-08 confirmed.
- Original Rib vs Bit stays live, untouched, on its existing infra throughout Super Turbo development.
- Scope floor: 16-bit graphics, 16-bit audio, selectable character skins, new hazards, Best-of-N match format with win-count tracking, plus whatever else surfaces during development.

### Not yet decided — blocking first feature sessions

- **Graphics pipeline.** Real sprite sheets/texture atlas vs. procedural `Graphics`-shapes redrawn in a 16-bit palette. Blocks: character skins work, hazard visual work, theme.js changes. **Candidate-sprite-path prep is largely done** (see 2026-08-08 entry) but the decision itself isn't locked until there's an actual in-engine mockup to react to.
- **Audio pipeline.** Real 16-bit audio files vs. synthesized Web Audio tones re-tuned to sound chiptune-like. Blocks: any sound work. **No work started on this thread yet.**

Both should be settled — ideally with a quick mockup or audio sample, same "mockup before code" principle that worked well for the board-redesign visual pass — before the first Code session touching graphics or sound.

### Not yet started

- Netlify site + Railway service provisioning, new `VITE_WS_URL` env var — `.env.example` still has the generic placeholder, unconfirmed whether real infra is provisioned yet (couldn't verify from repo contents alone, worth a direct check).
- ClickUp list setup for Super Turbo.
- In-engine sprite mockup (see 2026-08-08 entry) — the actual next step before the graphics-pipeline decision can be made.
- All other feature work: skins, new hazards, Best-of-N, win count, audio overhaul.

### 2026-08-08 — candidate sprite-path prep (not a locked decision)

Sourced "Frogs Pixel Asset Pack" (itch.io, pop-shop-packs) as a candidate for the sprite side of the graphics-pipeline decision. Work done so far, all as reference/candidate material, nothing wired into `src/`:

- Finalized a 6-color skin roster (red, green, blue, purple, teal, magenta) chosen to avoid hue collisions with existing hazard colors in `theme.js` (dropped brown/orange/yellow — they matched `log`, `car`, and `sportsCar` respectively) — see `assets/reference/frog-pack-1/`.
- Confirmed the pack's `hats/` overlay files are frame-aligned to the body sheets, validating a color-frog + layered-hat-accessory approach to skins/cosmetics.
- Built and independently verified a Phaser texture atlas (`assets/reference/frog-pack-1/frog_atlas.json`) with all 20 frames classified into the pack's real animations (idle ×10, idle-judging ×1 — soft call, croak ×3, jump ×2, hurt-sitting ×3, hurt-jumping ×1) and centered `sourceSize`/`spriteSourceSize` to match `frogFactory.js`'s existing center-anchor convention.
- Confirmed this pack has only one facing direction baked in — `flipX` covers left/right, up/down has no dedicated art. Not a regression (current procedural frog only shifts pupils, doesn't rotate the body) but a real constraint to weigh in the final decision.
- Regenerable tooling: `tools/recolor_frog_sprite.py` (new colors via HSV hue reassignment) and `tools/build_frog_atlas.py` (atlas regeneration).
- License note: pack forbids running its assets through generative AI software — see memory for full terms.

**Next step:** wire `frog_atlas.json` + `frog_blue_spritesheet.png` into a small standalone Phaser mockup (not `frogFactory.js` itself — keep it fully reversible until the decision is locked) to actually see the sprite animate at real in-game scale, including a hat overlay composited on top. That mockup is what turns this from "looks good in static crops" into an actual yes/no on the graphics-pipeline decision.

---

## Backlog — Prioritized

### Queued, not started

- **Repo + infra fork** (first task, blocks everything else) — clone with history, new GitHub repo, new Netlify site, new Railway service, new env vars. Confirm original deployment untouched afterward.
- **Graphics pipeline decision** — sprite sheets vs. redrawn procedural shapes. Needs a mockup pass before committing.
- **Audio pipeline decision** — real files vs. re-tuned synthesis. Needs a listening sample before committing.
- **Character skins** — cosmetic character select before match start. Depends on graphics pipeline decision. Server-broadcast pattern required (see CLAUDE.md's Lane-plan broadcast note) so both clients render the same skin for the same player.
- **New hazard types** — additional Frogger-style hazards beyond the current 7 (log, shortLog, turtle, car, sportsCar, truck, cyberTruck). Follow the existing hitbox-rectangle + decorative-Container pattern unless the graphics pivot changes it.
- **Best of N match format** — match-length selection (3/5/etc.), match-level win counter layered above the existing round-level `roundGate`/`scoring.js`, HUD display for series score.
- **16-bit visual overhaul** — full pass once the graphics pipeline is decided.
- **16-bit audio overhaul** — full pass once the audio pipeline is decided, including whatever the equivalent of the still-unwritten `playTongue()` sound ends up being in this edition.
- **"Anything else"** — scope explicitly left open at kickoff. Revisit this doc each session to add newly-surfaced ideas rather than letting them go untracked.

### Inherited, not yet triaged for Super Turbo

These were open on the original Rib vs Bit backlog at fork time. Decide per-item whether Super Turbo inherits them, fixes them independently, or leaves them as original-only:

- PC sounds queue while the Chrome window is unfocused, flush on refocus (`86baqubwh` on the original board) — likely a browser-level Web Audio throttling behavior, not a game bug. Revisit if the audio pipeline changes.
- `SAFE: 6` row alias cleanup — cosmetic dead-code removal, not urgent.
- Lane/pad-column data duplicated as hand-typed literals across `server/constants.js`, `src/config/lanes.js`, `src/config/gameTuning.js`, no shared import enforcing consistency. Worth fixing here even if the original never does, especially once new hazards start adding more lane defs to keep in sync.

---

## Key Architectural Facts (inherited — confirm still true as Super Turbo work proceeds)

- Board grid is 15 cols × 15 rows. `GAME_WIDTH`/`GAME_HEIGHT` are derived, not literal.
- `Phaser.GameObjects.Polygon`'s default origin does not correctly center point sets defined symmetrically around (0,0). Any polygon-based decoration (including new hazards) must define points in `0..width, 0..height` space.
- `chooseBounds()` in `server/GameRoom.js` keys speed-variance overrides partly on `def.type`, not purely on `def.row` — renaming or adding a hazard type needs a matching check there.
- Vehicle/hazard cosmetic variants are resolved server-side and broadcast, not rolled independently per client. Character skins must follow this same pattern.
- Player IDs are literally `'red'` / `'blue'` — keep this separate from cosmetic skin identity.
- Server tick rate is 20/sec = 50ms, snapped not interpolated.
- Audio uses Phaser's own `scene.sys.game.sound.context`. Never create a separate `AudioContext`, regardless of which audio pipeline gets chosen.
- Local mode (server-less, one keyboard) is confirmed unreachable in the current deployed setup — decide early whether Super Turbo keeps or drops this dead branch.

---

## Key Principles / Learnings (inherited, still applicable)

- **Verify against library source when a visual bug's cause isn't obvious from your own code**, rather than guessing from memory.
- **A rename or new addition can have hidden downstream effects beyond its stated scope** — check for other places matching on the same string/type before assuming a change is isolated.
- **Mockup before code, for visual/design decisions.** Directly relevant here: sign off on the 16-bit art direction and a hazard's shape/color/direction before spending Code session time on it.
- **Verify mechanism, not plausibility.** Demand device readings, file evidence, or library-source evidence before approving a fix.
- **Instrument → confirm → fix → strip** when a draw path or timing is unclear.
- **Constraint waivers are explicit** — record them consciously, never bypass silently.
- **Test the full matrix** for any networked audio/visual: local keyboard, local touch, opponent-fires-both-directions.

---

## Dev Commands

```bash
npm run dev        # Vite — project root
# separate terminal, in server/:
npm run dev        # node --watch index.js — WS server
npm run build       # production build
```

---

## ClickUp

*Not yet set up for Super Turbo.* Create a new list (or new folder within the existing space) once the repo fork is complete — don't file Super Turbo tasks into the original's main list (`901415825223`), keep the two projects' tracking separate to match the separate-repo decision.
