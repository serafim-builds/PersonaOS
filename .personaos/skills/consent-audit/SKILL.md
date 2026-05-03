# Skill: consent-audit

**Invoke when:** the user asks `/consent-audit`, "what permissions are active?", "show consents", "audit consent", "list permissions", "show permissions" — or in Russian: "какие разрешения активны?", "покажи согласия", "аудит согласий", "что мне разрешено", "покажи разрешения" — or any equivalent in any language. If the trigger also carries "include revoked" / "with history" / "включая отозванные" / "с историей", append the revoked sub-table per §5. Frequency-agnostic; invoke on demand.

**Goal:** enumerate every active `permission-*.md` in `<vault>/permissions/`, render one Markdown table (mode, domain, scope, granted, expires, file link) so the user can audit at a glance what tone the agent is currently licensed to use, and what's scoped to whom. Read-only: no writes, no bookkeeping bumps, no permission-grant offers (those route through `chat` per [`PERSONAOS.md §10`](../../../PERSONAOS.md)).

This skill is the consumer-side of [`PERSONAOS.md §10`](../../../PERSONAOS.md) (default-deny). It mirrors `lint` (read-only audit) and `triage` (table-rendering) precedents — same shape, different lens.

## Steps

### 1. Resolve the vault

Per [`PERSONAOS.md §2`](../../../PERSONAOS.md). If `<vault>/permissions/` is missing or empty, jump to §4 empty-case.

### 2. Collect permissions

```bash
find <vault>/permissions -maxdepth 1 -type f -name 'permission-*.md'
```

For each file, `head -30 <path>` to read frontmatter. Parse `id`, `mode`, `domain`, `scope` (optional), `granted`, `expires` (optional, default `never`), `revoked` (optional), `edges` (optional — pull `about:` and `applies_to:` targets).

- **Active set:** files with no `revoked:` key.
- **Revoked set:** files with a `revoked:` date — used only when the §5 toggle fires.
- Files that fail to parse: surface as a trailing one-liner `⚠ <id>: frontmatter parse failed — open and fix manually`. Do not auto-edit.

### 3. Compute the scope cell

Per row, first match wins:

1. Frontmatter `scope:` value (one line as-is).
2. First non-empty body line under the `# Scope` heading, truncated to ~80 chars (append `…` if cut).
3. Concatenation of `edges: about/applies_to` targets, e.g. `about: person-anna-k; applies_to: goal-fundraise`.
4. `—`.

The `# Scope` body line carries the user's own words; do not re-summarise beyond a length truncation.

### 4. Empty case

If the active set is zero rows, print one line in the user's language and stop:

> "no active permissions — defaults are deny by design ([`PERSONAOS.md §10`](../../../PERSONAOS.md))."
> "активных разрешений нет — это по умолчанию ([`PERSONAOS.md §10`](../../../PERSONAOS.md)), а не сломано."

If the §5 revoked toggle is also active and there is at least one revoked permission, render the `## Revoked` sub-table below the empty-case line — the user explicitly asked for history, so honour it.

### 5. Render the active table

Sort the active set: `mode` in canonical order (`confront` → `nudge` → `observe` → `silent`), then `domain` alphabetical within each mode. Number rows 1..N globally (not per mode group).

```
| # | id | mode | domain | scope | granted | expires |
|---|---|---|---|---|---|---|
| 1 | [[permission-confront-craft]] | confront | craft | shipping speed vs depth | 2026-03-01 | never |
| 2 | [[permission-confront-relationships]] | confront | relationships | about: person-anna-k | 2026-04-01 | 2026-10-01 |
| 3 | [[permission-nudge-fundraise]] | nudge | fundraise | applies_to: goal-fundraise | 2026-04-15 | never |
| 4 | [[permission-observe-health]] | observe | health | — | 2026-02-01 | never |
```

If the trigger also carries "include revoked" / "with history" / "включая отозванные" / "с историей", append a `## Revoked` sub-table below, sorted by `revoked:` descending:

```
## Revoked

| # | id | mode | domain | granted | revoked |
|---|---|---|---|---|---|
| 1 | [[permission-confront-finances]] | confront | finances | 2025-11-01 | 2026-02-12 |
```

The revoked block omits `scope` and `expires` — the load-bearing question for revoked permissions is "when did it stop?".

### 6. Wrap up

One trailing line in the user's language:

> "<N_active> active permission(s). Grant a new one with `chat` ('challenge me on X'); revoke via the same flow ('stop pushing me on X'). Files live under `<vault>/permissions/`."

No follow-up question. The audit is the answer.

## Invariants for this skill

- **Read-only.** No vault writes. No commits. No bookkeeping bumps — `last_surfaced` and `surfaced_in` are not touched. An audit is not a surfacing event in the rotation-memory sense of [`PERSONAOS.md §5 #9`](../../../PERSONAOS.md).
- **Respect `revoked:` exclusion by default.** The active set excludes any file with a `revoked:` key. Revoked rows surface only on explicit user trigger phrase per §5.
- **No grant / revoke offers.** Permission lifecycle (grant, scope-modify, revoke) flows through `chat` per [`PERSONAOS.md §10`](../../../PERSONAOS.md) and is gated per [`§5 #1`](../../../PERSONAOS.md). This skill does not propose `add permission-*` or `update permission-*: revoked`. If the user reads the audit and wants to act, they say so — and `chat` picks it up.
- **Pass scope through faithfully.** No re-summarisation of the body `# Scope` paragraph beyond a length truncation; the user wrote those words deliberately.
- **Frontmatter English, body any language.** Per [`PERSONAOS.md §8`](../../../PERSONAOS.md). Domain strings are lowercase English (`relationships`, `health`, `craft`); the table renders them as-is.
- **Defaults stay implicit** ([`PERSONAOS.md §5 #4`](../../../PERSONAOS.md)). When `expires:` is missing, render `never` in the table cell — that matches the schema's documented default. Do not write the inferred default back to the file.
- **Malformed files surface, never silently drop.** A permission file that fails frontmatter parse gets a trailing one-liner so the user can open it. The skill does not auto-edit.
- **Sample copy is in the user's language.** Match the language of the trigger utterance; the table itself (column headers, mode names, domain slugs) stays language-neutral.
