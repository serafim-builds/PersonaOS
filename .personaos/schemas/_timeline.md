# Timeline-typed fields

Some entity fields are **temporally significant** — knowing what the value was last year is as useful as knowing what it is now. For these fields, scalar storage is destructive: a RECONCILE rewrites the field and the prior value disappears into `git log -p`. Timeline-typed fields keep the history flat in YAML so it stays grep-able.

## The shape

A timeline-typed field is an array of entries:

```yaml
relation:
  - from: 2025-11-01
    value: dating
  - from: 2026-02-01
    value: partner
    note: Made it official
```

Each entry carries:

- `from:` — ISO date (`YYYY-MM-DD`) marking when this value started. Required.
- `value:` — the value itself. Type matches what the field would hold as a scalar (string for `relation`, enum for `goal.state`, etc.). Required.
- `note:` — optional one-liner. Skip when there's nothing to add.

That's the whole shape. No `until:`, no `source:` per-entry — `until` is implicit from the next entry's `from`, and per-entry source is more drift than signal.

## Append-only by convention

Timeline entries are append-only the same way `metric.history` is: the chat skill never rewrites or deletes a past entry, and the latest entry is conventionally last. Corrections to past entries are manual file edits, not chat-driven.

This is why timeline fields are **CONNECT, not RECONCILE**. A relation change from `dating` to `partner` is not a contradiction to reconcile; it's the next entry in a series.

## Backward-compat: scalar form is still valid

A scalar at one of these fields is a valid degenerate timeline — treat it as a single entry whose `from:` is unknown:

```yaml
relation: dating       # scalar form, still legal
```

Readers handle both:

```python
latest = field[-1]["value"] if isinstance(field, list) else field
```

The chat skill's first write to a scalar field upgrades it to the array form in the same commit (see `personaos/.personaos/skills/chat/SKILL.md` → CONNECT → "Timeline-field change").

## Distinct from `metric.history`

Don't conflate the two:

| | Timeline-typed field | `metric.history` |
|---|---|---|
| Entry semantics | State **interval** (`from` is when this value started) | **Point measurement** (`date` is when the data point was recorded) |
| Date key | `from:` | `date:` |
| Where it lives | A field on `person`, `profile`, `goal` (and future entities) | The dedicated `history:` array on `metric` |
| Sibling field | None — the latest entry IS the current value | `current:` (rewritten alongside today-dated appends) |

Same atomicity story (one append = one commit, D2 holds), different semantics.

## Opt-in fields

| Entity | Field | Notes |
|---|---|---|
| `person` | `relation` | friend / colleague / partner / ex-partner / mentor / ... |
| `person` | `role` | role at the person's organisation or relationship; timeline-typed from creation |
| `profile` | `locations` | each element is either a scalar string (legacy) or a `{from, value, note?}` entry |
| `goal` | `state` | `active` / `paused` / `done` / `abandoned`; latest entry's value is the canonical current state |
| `question` | `state` | `open` / `resolved` / `abandoned`; latest entry's value is the canonical current state |
| `project` | `state` | `active` / `paused` / `done` / `abandoned`; latest entry's value is the canonical current state |

`name`, `aliases`, `tags`, `id`, slugs, IDs, `created` — these stay scalars. Don't over-apply the pattern.

## LOOKUP recipes

- **Current value** — `head -20 <vault>/<dir>/<id>.md`. The latest timeline entry is conventionally last; the scalar form is legible as-is.
- **What was X on date Y** — `yq '.relation | (if type == "!!seq" then (map(select(.from <= "<DATE>")) | .[-1].value) else . end)' <vault>/people/person-x.md`. Returns the entry whose `from:` is the latest date ≤ Y; falls back to the scalar form when the field is degenerate.
- **All transitions for one entity** — `yq '.relation' <vault>/people/person-x.md` dumps the array. For a per-commit history, `git -C <vault> log -p -- <vault>/people/person-x.md` walks the appends.
