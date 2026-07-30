# Rib vs Bit: Super Turbo

The next edition of **Rib vs Bit**, a 1v1 browser Frogger game built with [Phaser 3.60.0](https://phaser.io/) and Vite. Two frog characters race across a shared board of river and road lanes to capture lily pads and score points.

This repo is a fork of the original [Rib vs Bit](https://github.com/ClanNorris/rib-vs-bit), cloned with full git history. It has its own Netlify site and Railway service — the original stays live and untouched. Named after the Street Fighter II → Super Street Fighter II Turbo jump: same game at its core, a meaningfully bigger edition on top.

Planned for this edition: a 16-bit visual and audio overhaul, selectable character skins, new hazard types, and a Best-of-N match format with win-count tracking. See `CLAUDE.md` for full architecture notes and `super-turbo-status.md` for current project status and backlog.

## Commands

```bash
npm run dev       # start Vite dev server (hot reload)
npm run build     # production build → dist/
npm run preview   # serve the production build locally
npm test          # run the vitest suite
npm run test:watch  # vitest in watch mode
```

The multiplayer backend runs separately:

```bash
cd server
npm run dev        # node --watch index.js — WebSocket server
```

## Multiplayer

Online play uses a server-authoritative WebSocket architecture. Join a room with the `?room=abc123` query param. See `CLAUDE.md`'s Multiplayer section for the full server tick model and networking notes.

## Deployment

- **Frontend:** Netlify, base directory repo root, build command `npm run build`, publish directory `dist`.
- **Backend:** Railway, root directory set to `server`.
- Requires `VITE_WS_URL` set as a Netlify build-time env var, pointing at this repo's own Railway `wss://` domain. Must not be marked "secret" in Netlify, since Vite inlines it into the public JS bundle.

## Docs

- [`CLAUDE.md`](./CLAUDE.md) — architecture, systems, gotchas, and open decisions for this edition.
- [`super-turbo-status.md`](./super-turbo-status.md) — current project status, backlog, and session-start checklist.

## License

MIT — see [`LICENSE`](./LICENSE).
