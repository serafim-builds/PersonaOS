# Skill: triage

**Invoke when:** the user runs `/triage`, asks to "разбери залежавшиеся заметки", "разбери старые заметки", "просрочка", "stale notes", "expired notes", "clean the inbox", "разобрать inbox" — or any equivalent phrasing in any language. Frequency-agnostic: invoke on demand. Triage is the consumer-side of the `note` TTL policy (`PERSONAOS.md` §7) — without it, expired notes accumulate harmlessly but unused.

**Goal:** walk every `<vault>/notes/note-*.md` whose `expires:` is past today, render a single decision table (one row per expired note), and apply user directives (extend / migrate / archive) until the residue is empty or the user says stop. Writes are ambient under `PERSONAOS.md §5 #1`; the user directive line itself is the gate for `git rm` (the destructive op of §5 #1) — no extra "are you sure?" per row.

This skill follows the protocol in `PERSONAOS.md` (CLASSIFY → LOOKUP → BRANCH → COMMIT). The three triage actions map cleanly onto existing primitives:

- **extend** → CONNECT (`update note-X: expires` — single-file commit).
- **migrate** → REMEMBER target as `event` / `goal` / `metric` / `question` / `project` / `person` with `source: inferred` and `derived_from: [<note-id>]`, then `archive` the source note. Two commits per migration, never squashed.
- **archive** → `git rm <vault>/notes/note-X.md` and commit `archive <note-id>`. Git history is the archive — there is no `<vault>/archive/` directory by design.

It differs from `recap`, `insight`, `bridge`, `confront`, and `lint`:

- `recap` aggregates a closed week into one frozen snapshot; triage operates on the inbox directly and mutates many files across many commits.
- `insight` and `bridge` *produce* new inferred notes; triage *prunes or reclassifies* existing ones.
- `confront` requires an active `permission-confront-<domain>` and pushes back on contradictions; triage is data hygiene, not judgement, so it carries no permission gate.
- `lint` is a read-only structural integrity check; triage applies user-directed changes.

## Steps

### 1. Resolve `<vault>` and collect expired notes

Use the `PERSONAOS.md` §2 vault resolution rules — same idiom as `recap` §1. The output is a single absolute path `<vault>` (e.g. `/Users/<user>/PersonaOS-vault`). If the vault is missing or has no `<vault>/profile/me.md`, exit with one line in the user's language ("the vault isn't ready for triage yet") and stop. No write.

Collect candidates:

```bash
find <vault>/notes -maxdepth 1 -type f -name 'note-*.md'
```

For each candidate, `head -20 <path>` to read frontmatter. Parse `expires:`:

- `expires: never` → **skip** (excluded from triage by user override).
- `expires: <YYYY-MM-DD>` and date `>= today` → **skip** (still in TTL window).
- `expires: <YYYY-MM-DD>` and date `< today` → **include** as expired.
- Missing or unparseable `expires:` → **include** as expired AND flag in the row's `rec.` column as `extend (missing expires)` so the user notices the malformed file.

Sort the included set by `expires:` ascending (oldest expired first). Today's date for comparison comes from the conversation's `currentDate` context.

### 2. Empty-list escape

If zero rows: print **one line** in the user's language and stop. No commit. Examples:

> "Нет просроченных заметок. (Inbox чистый.)"
> "No expired notes. (Inbox is current.)"

This mirrors the no-padding precedent of `recap` §5, `insight` §4, and `bridge` §4.

### 3. Per-row summary

For each expired note, compute the row:

- **#** — 1-indexed row number (renumbered after each batch — see §8).
- **title** — the body's first `# ` H1, falling back to `title:` frontmatter, falling back to the slug portion of the filename.
- **age** — `today - created` in days (integer).
- **expired** — `today - expires` in days (integer; positive means past TTL).
- **top-3 entities** — merge the frontmatter `links:` array with every `[[wiki-link]]` parsed from the body. Dedupe. Rank by occurrence count (descending). Take the first three. Show as `[id-1, id-2, id-3]`. If empty, show `—`.
- **rec.** — recommended action per §4.

### 4. Recommendation heuristic (advisory)

Per row, scan the body for the first match in this priority order. The recommendation is **advisory only** — the user can override every row.

1. **migrate to event** — body matches any of `\b(happened|met|attended|saw|talked to|on \d{4}-\d{2}-\d{2}|today|yesterday|last (week|month))\b` (case-insensitive, English) OR `(виделся|встретился|сходил|был на|провели|поговорил|созвон|встреча)` (Russian).
2. **migrate to goal** — body matches `\b(want to|goal|by Q[1-4]|target|finish|launch|ship)\b` (English) OR `(хочу|план|цель|по итогам|запустить|сделать)` (Russian).
3. **migrate to metric** — body matches `\b(\d+(\.\d+)?\s*(kg|lbs|km|hrs?|hours?|%|USD|\$))\b` (English numerics) OR `(зарплата|сплю|трениров|вес|сессии в неделю)` paired with any digit (Russian numerics).
4. **migrate to question** — body ends with `?`, OR body matches `\b(should I|what if|whether|consider|torn between|haven't decided)\b` (English) OR `(не знаю|не решил|думаю про|выбираю между|или-или)` (Russian).
5. **archive** — top-3 entities is empty AND age > 60 days (orphan + old, no graph anchor).
6. **extend** — default fallback (+30 days from today).

The regexes are intentionally Russian-and-English-leaning; languages outside that set will mostly fall through to **extend**, which is the safe default. The user is the authority — recommendations are nudges, not decisions.

### 5. Render decision table

Print a single Markdown table:

```
| # | title | age | expired | top-3 | rec. |
|---|---|---|---|---|---|
| 1 | Conversation about funding round | 47d | 17d | [person-sergey-ivanov, goal-fundraise] | migrate event |
| 2 | Random thought on weekly cadence | 95d | 65d | — | archive |
| 3 | Idea about hiring | 35d | 5d | [goal-hire-junior-backend] | extend |
```

Below the table, print a compact legend (the directive grammar — see §6). Then await the user's directive line.

### 6. Accept directive line

Parse the user's reply against the grammar below. Match priority is top-down; first match wins. If no rule matches, **echo the parse and ask one short clarifying line** — never act silently.

**Single-row directives:**

- `<n>: extend [<days>]` — default 30 days; e.g. `1: extend` or `3: extend 14`.
- `<n>: archive` — `git rm` the source note.
- `<n>: migrate <type> [as <slug>]` — `<type>` ∈ `{event, goal, metric, question, project, person}`. Optional explicit slug; otherwise derive from title/body.
- `<n>: keep` — drop from this run's residue without acting (postpones the decision).

**Range / list directives:**

- `<n>,<m>,<k>: <action>` — comma list of row numbers, single action.
- `<n>-<m>: <action>` — inclusive range.

**Bulk directives:**

- `all extend` / `all archive` — apply to every remaining row.
- `extend all mentioning <entity-id>` — filter the residue to rows whose top-3 entities include `<entity-id>`, then extend each.
- `archive all from <YYYY-MM>` — filter the residue to rows whose `created:` falls in that month, then archive each. `archive all from <month-name>` (e.g. `archive all from October`) is also acceptable; resolve against the current calendar year unless the user qualifies otherwise.
- `migrate all matching /<regex>/ as <type>` — filter the residue to rows whose title matches `<regex>`, migrate each to `<type>`.

**Control directives:**

- `stop` / `done` / `выход` / `всё` — exit cleanly. Print closing line per §9.
- (empty line) — reprint the residue table without changes.

### 7. Apply directive (per matched row)

Apply the directives one row at a time, in row-number order, each its own commit. Never batch fact-commits (D2 — `PERSONAOS.md §5 #8`).

#### extend → CONNECT

1. Compute `new_expires = today + N days` (default `N = 30`).
2. Rewrite the note's `expires:` frontmatter field to `<new_expires>`. Body unchanged.
3. `git -C <vault> add notes/<note-id>.md && git -C <vault> commit -q -m "update <note-id>: expires"`.
4. One announcement line: `extended [[<note-id>]] → <new_expires>`.

#### archive → destructive

1. `git -C <vault> rm notes/<note-id>.md` (this stages the deletion).
2. `git -C <vault> commit -q -m "archive <note-id>"`.
3. One announcement line: `archived [[<note-id>]]`.

The directive line (`<n>: archive` or a bulk variant) is the user gate per `PERSONAOS.md §5 #1`. No extra prompt per row.

#### migrate → REMEMBER target + archive source

1. **Build target frontmatter** per the chosen `<type>`. Defaults below; `source: inferred` and `derived_from: [<note-id>]` are mandatory on every migration target (`PERSONAOS.md §3`, `_provenance.md`).

   - **event** — `id: event-<happened>-<slug>`, `type: event`, `happened:` (parse a date from the body; fall back to the note's `created:`), `kind:` (default `observation`; pick `meeting`/`conversation`/`milestone`/`decision-point` if the body suggests one), `participants: []`, `topics: []`, `created: <today>`, `source: inferred`, `derived_from: [<note-id>]`. Slug derived from note title or user-supplied.
   - **goal** — `id: goal-<slug>`, `type: goal`, `name:` (from H1 or filename), `state: active`, `created: <today>`, `source: inferred`, `derived_from: [<note-id>]`.
   - **metric** — `id: metric-<slug>`, `type: metric`, `name:`, `unit:`, `current:`, `history: [{date: <today>, value: <current>}]`, `source: inferred`, `derived_from: [<note-id>]`. **Requires user clarification:** the note rarely names `unit:` and `current:` unambiguously. Ask one short follow-up: `metric-<slug>: unit + current value?`. If the user doesn't engage in one turn, fall back to **extend** rather than write a half-formed metric.
   - **question** — `id: question-<slug>`, `type: question`, `name:`, `state: open`, `opened: <today>`, `options:` (parse from the body — at least two; a single-option dilemma is just an undeclared goal). `source: inferred`, `derived_from: [<note-id>]`. **Requires** ≥ 2 options; ask one short follow-up if the body has fewer. Fall back to **extend** on no engagement.
   - **project** — `id: project-<slug>`, `type: project`, `name:`, `state: active`, `created: <today>`, `members: [<goal-id>, <goal-id>, ...]`, `source: inferred`, `derived_from: [<note-id>]`. **Requires** ≥ 1 resolvable goal-id member; ask one short follow-up if absent. Fall back to **extend** on no engagement.
   - **person** — `id: person-<slug>`, `type: person`, `name:`, plus any `role:` or `relation:` surfaceable from the body; `source: inferred`, `derived_from: [<note-id>]`. The note's `links:` and `[[wiki-links]]` to the migrated person are preserved on the new file's `links:` array.

2. Write the target file under the entity's directory.
3. `git -C <vault> add <type-dir>/<target-id>.md && git -C <vault> commit -q -m "add <target-id>"`.
4. `git -C <vault> rm notes/<note-id>.md && git -C <vault> commit -q -m "archive <note-id> (migrated)"`.
5. One announcement line: `migrated [[<note-id>]] → [[<target-id>]]`.

Two commits per migration, never squashed.

#### keep

No write, no commit. Just drop the row from the residue this run.

### 8. Re-render residue

After each directive batch lands (could be one row, a range, or a bulk filter), drop the affected rows from the residue. If the residue is non-empty, **renumber** the remaining rows from 1 and reprint the table (§5). Then accept the next directive (§6).

Loop until the residue is empty or the user issues `stop`. Empty residue exits cleanly (no extra prompt) — print the closing line and end.

### 9. Closing line

Print **one line** in the user's language with the run totals:

> "<n_migrated> migrated, <n_extended> extended, <n_archived> archived."
> "<n_migrated> мигрировано, <n_extended> продлено, <n_archived> заархивировано."

If all three counters are zero (the user typed `stop` immediately, for example), print "no changes" instead. No padding, no ceremony.

## Invariants for this skill

- **Never act without an explicit user directive.** Recommendations in §4 are advisory; only the directive line in §6 authorises a write. This is the user gate that makes `git rm` safe under `PERSONAOS.md §5 #1` without per-row confirmation.
- **Never auto-touch notes whose `expires: never`.** That value is the user's explicit override; triage respects it.
- **Migration targets always carry `source: inferred` + non-empty `derived_from: [<note-id>]`** per `PERSONAOS.md §3` and `_provenance.md`. The coherence linter's provenance check picks this up automatically.
- **One commit per logical action.** extend = 1 commit; archive = 1 commit; migrate = 2 commits (target REMEMBER, then source archive). Never squashed. D2 (`PERSONAOS.md §5 #8`) holds.
- **Migrations of underspecified entities fall back to extend.** If the user doesn't supply the required clarification (metric `unit` + `current`, question `options` ≥ 2, project `members` ≥ 1) within one turn, extend the note instead of writing a half-formed entity. Surface the fallback in the announcement line: `extended [[<note-id>]] (migration deferred)`.
- **All-or-nothing per directive batch.** If a `git rm` or `git add` fails mid-batch, stop, report the failure, and never half-apply the remaining rows in that batch.
- **Ambiguous directives pause.** If the parser can't decide between two interpretations, echo the parse and ask one short line. No silent action.
- **Frontmatter English, body any language, slugs English.** Per `PERSONAOS.md §8`. Migrated targets follow the same rule.
- **No permission gate on the skill.** Triage is data hygiene; permissions gate confrontation phrasing per `PERSONAOS.md §10`. If a hard observation about a note is tempting ("you said you'd ship X and let it expire"), soften it — that's `confront`'s job behind a `permission-confront-<domain>`.
- **No bookkeeping bumps.** Triage doesn't surface entities to the user the way `chat`, `insight`, `bridge`, or `recap` do; it acts on them. Skip the trailing `chore: bump last_surfaced` — there is no rotation memory to update.
- **Defaults stay implicit** (`PERSONAOS.md §5 #4`). On migration targets, write `source: inferred` + `derived_from:` (mandatory); omit `confidence: high`.
