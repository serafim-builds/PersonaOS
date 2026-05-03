# Provenance — `derived_from:`

This file documents the `derived_from:` frontmatter field shared by all PersonaOS entity types. It is the **structured channel** for "this fact was derived from those entities."

`derived_from:` is the structured complement to:

- The body `# Evidence` block — verbatim quotes from the cited sources, the human-readable narrative.
- Inline citations on profile bullets (`- **slug** — _"<quote>"_ ([[note-...]])`) — per-bullet attribution inside body sections.

Where inline citations and body quotes are for *humans*, `derived_from:` is for *grep* and the coherence linter — one flat list of entity ids the agent walked when forming the inferred fact.

## When required

`derived_from:` is required exactly when `source: inferred`. The mapping is:

- `source: self-reported` (default) — the user stated the fact directly. `derived_from:` is not written.
- `source: imported` — the fact came from an external integration (future MCP). `derived_from:` is not written; the integration is the source.
- `source: inferred` — the agent derived the fact from one or more vault entities. `derived_from: [entity-id, ...]` MUST be non-empty. An inferred write with no evidence is not valid.

The `chat` and `insight` skills enforce this at write time. When the agent is about to REMEMBER (or CONNECT a `source: inferred` field) and `derived_from:` would be empty, the skill asks one short LOOKUP-stage clarification ("на чём это основано?" / "what is this based on?"), resolves the cited entity ids, prefills `derived_from:`, then proceeds ambient. This is **not** RECONCILE — RECONCILE is reserved for semantic disambiguation (existing-vs-new conflicts).

## The shape

`derived_from:` is a flat list of entity ids — the same shape as `links:`, never the single-key-map shape used by `edges:`.

```yaml
---
id: note-2026-05-01-onboarding-insight
type: note
source: inferred
derived_from:
  - note-2026-04-29-story-pride
  - note-2026-04-30-story-deferred
links: [profile-me, note-2026-04-29-story-pride, note-2026-04-30-story-deferred]
---
```

Or inline:

```yaml
derived_from: [note-2026-04-29-story-pride, note-2026-04-30-story-deferred]
```

Each entry is the id of an existing entity in the vault. Per-source metadata (a quote, a span, a confidence) is intentionally not modelled — quotes belong in the body `# Evidence` block where prose can carry them. Keeping the field a single grep target preserves the invariant that one line of frontmatter answers one structural question.

## Self-reference is not allowed

An entity cannot list its own id in `derived_from:`. The chain bottoms out at user-stated (`source: self-reported`) or imported entities. The coherence linter does not currently police self-reference (cycle detection is a future card) but the convention is: don't.

## Two channels, not three — `evidence_for` is gone

A prior version of `_edges.md` documented `evidence_for` as a canonical typed edge expressing the *forward* direction of the same relation (a story-note carrying `edges: [evidence_for: profile-me]`). It has been removed. `derived_from:` on the inferred target is now the single structured channel for provenance. The forward direction stays computable:

```
git -C <vault> grep -l 'derived_from:.*<target-id>'
```

returns every entity claiming `<target-id>` as evidence. Don't re-introduce `evidence_for` as an edge; if the relation matters structurally, it lives on the inferred target.

## LOOKUP recipes

- **Walk the chain (one level)** — `yq '.derived_from' <vault>/<dir>/<id>.md` lists direct sources. Recurse by re-running per id; the chain bottoms out at entities with no `derived_from:` (i.e. `source: self-reported` or `imported`).

  Without `yq`: `head -20 <vault>/<dir>/<id>.md` shows the field inline; the latest entries on a complex inferred entity are conventionally listed first.

- **Reverse direction (who claims X as evidence)** — `git -C <vault> grep -l 'derived_from:.*<target-id>'` lists every entity whose `derived_from:` references `<target-id>`. This is the inverse of `evidence_for` without the duplication.

- **All inferred entities in the vault** — `git -C <vault> grep -lE '^source:\s*inferred\s*$'`. Combined with the recipe above, this gives "show me every conclusion the agent has ever drawn and what it was drawn from."

- **Provenance-broken references** — the coherence linter handles this: `python3 .personaos/hooks/coherence.py --vault <vault>` walks every `derived_from:` and flags entries pointing at missing files. The check defaults to `skip` and auto-promotes to `warn` the moment any file in the vault carries `derived_from:` (see `LINT_PROVENANCE` in `.env.example`). No manual grep needed.

## Commit shape

`derived_from:` is part of the entity's frontmatter and lands in the same commit as the entity itself — `add note-2026-05-01-onboarding-insight`. There is no separate `link <source-id>: derived_from <target>` commit. If `derived_from:` is later edited (a source was renamed, an extra cite is appended), it rides under `update <entity-id>: derived_from`.

## Schemas are hints

Per [PERSONAOS.md §3](../../PERSONAOS.md), schemas are guidance, not strict validation. Each entity schema (`{profile,person,goal,question,metric,event,note,permission}.json`) describes `derived_from:` as an array of strings; the "required when `source: inferred`" rule is documented per-schema and policed by the skill flow, not by JSON-schema-level conditional validation.
