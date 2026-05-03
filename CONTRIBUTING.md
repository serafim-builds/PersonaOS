# Contributing

PersonaOS is in early stage — v0.1 focuses on stabilising the agent's contract before broadening the surface area.

## What's most welcome right now

- **Bug reports.** Open an issue with the utterance + the vault state before/after. The atomic-commit history makes reproduction trivial.
- **Cross-tool compatibility reports.** Does PersonaOS work in your agent (Cursor, Codex CLI, opencode, Aider, Kimi)? File an issue with what auto-loaded and what didn't.
- **Stored view recipes** — share useful queries you've added to your `.views/` folder.
- **Documentation fixes.** Typos, broken links, unclear paragraphs in `PERSONAOS.md`.

## Before opening a feature PR

New entity types or skills land via discussion first — open an issue describing the use case. v0.1's deliberate scope freeze means we say "not yet" to most additions; saying it before you write code saves your time.

## How the protocol changes

`PERSONAOS.md` is the single source of truth for runtime behaviour. Schema, template, or skill changes that don't update `PERSONAOS.md` are incomplete — the agent reads `PERSONAOS.md`, not your PR description.

## Code of conduct

Be kind. Assume good faith. The [Contributor Covenant](https://www.contributor-covenant.org/) applies.
