# Contributing to Kora

Thanks for helping. A few rules keep the suite consistent.

## Workflow

1. Branch from `main` (`feat/...`, `fix/...`). `dev` is reserved for the shared dev server and is never a PR target for outside contributors.
2. Keep one concern per pull request and base it on `main`.
3. Use conventional commits (`feat:`, `fix:`, `docs:`, `chore:`). Release notes are generated from them.
4. CI must pass: manifest check, Lua syntax, no raw `print()`.

## Code rules

- Lua 5.4, `fx_version 'cerulean'`, `lua54 'yes'`. Format with StyLua (`.stylua.toml` in the repo).
- Server events validate source, distance, job, item counts and rate limits. Never trust the client.
- Use `kora_lib` helpers (cache, logger, notify, callbacks) instead of re-implementing them. UI uses `kora_theme`.
- No polling loops where an event, state bag or cache callback works. Clean up everything on resource stop.
- Player-facing text lives in `locales/en.lua` (`en` is mandatory). Do not hard-code English in notify calls.
- Debug flags ship `false`. Use the logger instead of `print()`.
- Schema changes are additive and guarded (`IF NOT EXISTS`, column checks).

## Licensing

Kora resources are GPL-3.0. By contributing you agree your contribution is licensed the same way.
Do not paste code you cannot relicense; third-party code keeps its own licence and notice.

## Security

Do not open public issues for security problems. See [SECURITY.md](SECURITY.md).
