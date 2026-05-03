# Typed edges — canonical reference

This file documents the `edges:` frontmatter field shared by all PersonaOS entity types.

`edges:` is the **structured** channel for relationships between entities. It is distinct from:

- `links:` — flat list of wiki-link IDs to entities that are *just mentioned*. No type, no semantics.
- Body wiki-links (`[[entity-id]]`) — narrative references inside prose. First-class but untyped.

When a relationship has structural meaning ("X blocks Y", "this note is evidence for that value"), use `edges:`. When the connection is just an ambient mention, leave it in `links:` or in body prose.

## Encoding

Each edge is a **single-key map** in an array. The key is the edge type (English snake_case), the value is the target entity's id.

```yaml
edges:
  - blocked_by: goal-startup-validation
  - triggers: note-2026-04-29-anna-call
  - about: person-anna-k
```

One line per edge. The shape is identical across every entity type's frontmatter.

Per-edge metadata (a `note:` field, a `since:` date, etc.) is intentionally not modelled. If you need to explain an edge, put the explanation in a `note-*` entity and link from the note's body — keeping the edge itself as a single grep target.

## Canonical types

Eight types cover the canonical vocabulary. Skills SHOULD prefer these over ad-hoc strings; `_edges.md` exists so the agent has one place to discover them.

| Type | Meaning | Typical source → target | Example |
|---|---|---|---|
| `blocked_by` | Source cannot progress until target resolves. | `goal → goal`, `goal → note`, `goal → person` | A goal waiting on another goal: `- blocked_by: goal-startup-validation` |
| `triggers` | Source initiates work or activity on target. | `note → goal`, `note → note` | A note that kicks off a goal: `- triggers: goal-write-postmortem` |
| `contradicts` | Source is evidence against target's claim or commitment. | `note → goal`, `note → profile` | A note showing slipping on a goal: `- contradicts: goal-daily-running` |
| `paused_until_resolution_of` | Source is paused and will resume only after target resolves. Pairs with `state: paused` on goals. | `goal → goal`, `goal → note` | A paused goal waiting on another: `- paused_until_resolution_of: goal-medical-checkup` |
| `about` | Source is materially *about* target (not just mentioning it). | `note → person`, `note → goal`, `permission → person` | A story-note that is fundamentally about someone: `- about: person-anna-k` |
| `caused_by` | Target is the cause; source is the effect. Inverse of `triggers` for cases where directionality is clearer in this direction. | `note → note`, `note → person` | A consequence note: `- caused_by: note-2026-04-29-conflict` |
| `relates_to` | Soft fallback. Use when none of the specific types fit but the relationship is structurally meaningful. | any → any | A loose structural tie: `- relates_to: goal-savings-target` |
| `works_at` | Source is affiliated with target organization (employment, membership, alumni, board seat). Multiple `works_at:` edges per source are allowed — past + current employers may coexist; the current employer is implied by the latest `person.role` timeline entry. The org file does NOT carry a back-pointer; the inverse is grep-computable. | `person → org`, `profile → org` | A person's employer: `- works_at: org-yandex` |

Provenance for inferred entities is **not** an edge. It lives in `derived_from:` on the inferred target — see [`_provenance.md`](_provenance.md). Don't re-introduce `evidence_for` as an edge type; the same relation is captured (and policed by the coherence linter) on the structured-channel side, and there is no need to write it twice.

`relates_to` is the escape hatch — prefer a specific type. If you find yourself reaching for `relates_to` repeatedly with the same source/target pattern, that's a signal the canonical list is missing a type.

## Inverses and symmetry

The coherence linter (`.personaos/hooks/coherence.py`, see [PERSONAOS.md §6 Tooling](../../PERSONAOS.md)) reads this section to decide which edge gaps are real (a missing reciprocal) vs intentional (an asymmetric directional edge). The check fires only on the rows where `Inverse:` is a type or `Symmetric:` is `yes`; rows marked `Inverse: —` and `Symmetric: no` are inherently directional and never produce findings.

| Type | Inverse | Symmetric |
|---|---|---|
| `triggers` | `caused_by` | no |
| `caused_by` | `triggers` | no |
| `blocked_by` | — | no |
| `paused_until_resolution_of` | — | no |
| `contradicts` | — | no |
| `about` | — | no |
| `relates_to` | — | yes |
| `works_at` | — | no |

Linter parsing rule: any row whose first cell is a backticked snake_case type is a declaration. `Inverse: —` (em dash or `-`) means no inverse pair. `Symmetric: yes` adds the type to the symmetry set; the linter then expects the same edge type back from the target to the source. New entries to the canonical list MUST include both columns so the linter knows whether to police reciprocity.

## When to use which

- The user says "X blocks Y" or "I can't do X until Y" → `blocked_by`.
- The user pauses a goal and names what unblocks it → `paused_until_resolution_of` on the goal.
- A story-note is fundamentally about a specific person (not just mentioning them) → `about: person-X` on the note.
- An inferred entity (insight note, derived bias) cites source story-notes / events / metrics → `derived_from: [...]` on the *inferred entity's frontmatter*, not as an `edges:` entry. See [`_provenance.md`](_provenance.md).
- The user says "X happened because of Y" → `caused_by` on the source.
- A permission applies to a specific person → `about: person-X` on the permission file (preferred over the legacy `links:` pattern).
- The user names someone's employer / school / community / client → `works_at: org-X` on the person or profile (the org file stays clean of inverse pointers; the inverse is grep-computable).
- None of the above and you'd reach for an ad-hoc type → use `relates_to` and consider whether the canonical list needs to grow.

## Schemas are hints

Per [PERSONAOS.md §3](../../PERSONAOS.md), schemas are guidance, not strict validation. The schema files (`{profile,person,goal,note,permission}.json`) define the **shape** of an `edges:` entry (single-key map; key is a string; value is an entity-id string) but do not `enum`-pin the type. Ad-hoc types are technically allowed but discouraged — they fragment grep queries.

If you find a recurring need for an ad-hoc type, propose adding it to the canonical list (Trello card) rather than seeding it across many vault files.

## Greppability recipes

Typed edges exist so `grep` can answer structural questions. Some patterns:

- **Everything blocked by goal X**:
  ```
  git -C <vault> grep -h 'blocked_by: goal-startup-validation'
  ```
- **Everything *about* a specific person**:
  ```
  git -C <vault> grep -h 'about: person-anna-k'
  ```
- **Every paused goal and what it's waiting on**:
  ```
  git -C <vault> grep -h 'paused_until_resolution_of:' goals/
  ```
- **Everyone affiliated with an org** (the inverse of `works_at:` — orgs don't carry a back-pointer):
  ```
  git -C <vault> grep -l 'works_at: org-yandex'
  ```
- **List every edge in the vault by type**:
  ```
  git -C <vault> grep -hE '^  - [a-z_]+:' | sort | uniq -c | sort -rn
  ```

## Commit shape

Each edge addition is its own commit ([PERSONAOS.md §4](../../PERSONAOS.md), D2). The commit verb stays `link`; the message includes both type and target:

```
link goal-startup: blocked_by goal-validation
link note-2026-04-29-conference: about person-anna-k
link permission-confront-relationships: about person-anna-k
link person-anna-k: works_at org-yandex
```

`git log --grep 'blocked_by'` then surfaces every blocking-edge addition across vault history.
