# Skill: recap

**Invoke when:** the user runs `/recap`, asks for a "weekly recap", "weekly summary", "weekly review", "итоги недели", "подведи итоги", "recap of last week" — or any equivalent phrasing in any language. Frequency-agnostic: invoke on demand. The cadence ("Sunday-night routine", "Monday morning") is a habit the user keeps, not a schedule the agent enforces.

**Goal:** aggregate the just-finished ISO week's vault activity into a single `recaps/recap-<YYYY>-W<WW>.md` snapshot capturing intended focus, observed actuality, structured `goal_movements:`, and structured `metrics:`. Always `source: inferred` with non-empty `derived_from:`. Writes are ambient (`PERSONAOS.md §5 #1`) — no "Save this?" prompt. If nothing in the vault moved, say so honestly and write nothing.

This skill follows the protocol in `PERSONAOS.md` (CLASSIFY → LOOKUP → BRANCH → COMMIT). It **only writes one file**: a recap. Any new fact about a person, goal, or event surfaced in conversation routes through `chat` separately — do not bundle it into the recap commit.

It differs from `brainstorm`, `insight`, `bridge`, and `confront`:

- `brainstorm` is a forward-looking planning ritual over a chosen review window — wins, misses, exactly one cross-domain insight, ranked next actions, a hard question.
- `insight` is a backward-looking observational pass over the entire vault — surprising noticings, no goal anchor, no time window.
- `bridge` connects active goals to forgotten entities — gap-finder, no time window.
- `confront` names a stated-vs-actual contradiction under an active permission — judgement, not aggregation.
- `recap` is a **structured weekly snapshot** — fixed ISO-week window, structured frontmatter (`goal_movements:`, `metrics:`) the rankers can grep without parsing prose. The longitudinal compounding artifact: this week's `# Next week framing` becomes next recap's `focus:`, so the practice grows roots over time.

## Steps

### 1. Resolve the week

Use `python3 -c "import datetime; t=datetime.date.today(); y, w, _ = t.isocalendar(); print(f'{y}-W{w:02d}')"` (or equivalent) — read the **3-tuple** `(iso_year, iso_week, iso_weekday)` and use `iso_year`, not the calendar year. At year boundaries the ISO year may differ (Mon 2025-12-29 belongs to `2026-W01`); naïve `today.year` produces the wrong slug.

**Default window** = the just-finished ISO week. Concretely:

- If today is Mon–Wed → recap last week (`current week - 1`).
- If today is Thu–Sun → recap this week (`current week`) only if the user explicitly asks ("recap this week so far"); otherwise still last week. The default leans toward "the week that just ended" because that's the snapshot semantic the entity is for.

**User overrides** — accept `recap last 2 weeks`, `recap-W17`, `recap of week 16`, or an explicit date range. Treat anything other than the default as a single user-clarification turn before proceeding.

### 2. LOOKUP — collect the week's substrate

Each recipe is one shell call (mirror `PERSONAOS.md §4` LOOKUP recipe style). Run them in sequence; collect every entity-id surfaced into reasoning context — that set is the seed for `derived_from:` and `links:`.

1. **Active goals at the end of the week** — `git -C <vault> grep -lE '^state:\s*active\s*$' goals/` lists goals still scalar-active. For timeline-typed `state:`, `head -20 <vault>/goals/<id>.md` shows the latest entry's `value:`. Read each active goal's frontmatter and the body's `# Notes / progress` block.
2. **Goal state transitions in the week** — `git -C <vault> log --since=<weekstart> --until=<weekend+1> --pretty=format:'%h %s' --grep='update goal-' --grep='state' --all-match`. Each hit names the goal whose `state:` was upgraded; read the file to extract `from_state` / `to_state` for the recap row.
3. **In-week events** — `git -C <vault> ls-files 'events/event-*.md'` then filter by date prefix matching the week (`event-<YYYY>-<MM>-<DD>-…`). For each, `head -20` to extract `participants:`, `topics:`, `kind:`.
4. **In-week metric movement** — list `<vault>/metrics/*.md`. For each, `head -30` and inspect `history:`: any entry whose `date:` falls in the week is movement. Compute `prior` = the value of the most recent entry **before** the week started (or 0 / unset if seed-only); `current` = the latest in-week entry's value (or post-week if user logged after week-end); `delta` = `current - prior`.
5. **Question state transitions** — `git -C <vault> log --since=<weekstart> --until=<weekend+1> --pretty=format:'%h %s' --grep='update question-'`. Resolved/abandoned questions are highlights, not goal_movements rows.
6. **Project state transitions** — `git -C <vault> log --since=<weekstart> --until=<weekend+1> --pretty=format:'%h %s' --grep='update project-'`. Same — highlights, not movements rows.
7. **Prior recap (for `focus:` continuity)** — `ls <vault>/recaps/recap-<YYYY>-W<prior-WW>.md 2>/dev/null && head -30 <vault>/recaps/recap-<YYYY>-W<prior-WW>.md`. The `# Next week framing` body block of the prior recap becomes this recap's `focus:` verbatim. Handle ISO-year boundaries when computing `<prior-WW>` — week 1 of year Y rolls back to last ISO week of year Y-1.
8. **Active permissions (gates phrasing per `PERSONAOS.md §10`)** — `ls <vault>/permissions/ 2>/dev/null && grep -L '^revoked:' <vault>/permissions/*.md`. Recaps don't deliver hard confrontation, but the `# Highlights` section may surface stated-vs-actual gaps; soften without an active matching `permission-confront-<domain>`.

If the vault is EMPTY (no `<vault>/profile/me.md`) or MINIMAL (profile only, no other entities), do **not** proceed. Tell the user, in their language: "the vault is too thin for an honest recap — accumulate a few `chat` interactions or run `brainstorm` first." Stop. No write.

### 3. SYNTHESIZE

Produce the recap content in reasoning context — frontmatter values + body sections — before any file write.

- **`goal_movements:`** — one row per active goal touched during the week. Classification:
  - State change in the week → `{goal: goal-X, delta: "<one-liner>", from_state: <old>, to_state: <new>}`.
  - No state change but the goal was named in any in-week event's `topics:`/`participants:`, in any in-week metric's `edges:`, or saw new commits on the goal file → `{goal: goal-X, delta: "<one-liner>"}` (no state fields).
  - No state change AND no week-touch → drop. Empty `goal_movements: []` is honest if the week was quiet on goals.
- **`metrics:`** — one row per metric whose `history:` had any in-week append: `{metric: metric-X, current: <C>, prior: <P>, delta: <C-P>}`. Drop unchanged metrics.
- **`focus:`** — verbatim from the prior recap's `# Next week framing` body block. Two fallback cases:
  - **No prior recap exists (first recap ever)** → write `focus: (no prior recap — first ever)` ambient, no question. The honest answer when no `# Next week framing` ever existed is to say so; the user can edit the recap file later if they want to backfill an intended focus, and the next recap's `focus:` will pull from this recap's `# Next week framing` block as normal. Keeps `/recap` ambient-flow on first run.
  - **Prior recap exists but its `# Next week framing` was empty/skipped** → ask the user one short question: "what was your intended focus for week <WW>?" then use the answer. The framing block is a forward-claim the user opted out of last week; honour that by asking once now rather than fabricating.
  Never invent `focus:` from active goals — that's the agent putting words in the user's mouth, which destroys the focus-vs-actual gap that gives the recap value.
- **`actual:`** — one-line summary of the week's dominant signal. Heuristic: name the dominant `event.kind` (most-frequent across in-week events) plus one example entity-id, OR the largest-magnitude `metric.delta` plus its metric-id, OR the most-significant goal state transition plus its goal-id. Whichever single signal best characterises what the week became.
- **`derived_from:`** — union of every entity-id read in step 2, deduplicated. Non-empty by construction (always at least the active goals; usually plus events, metrics, prior recap, and any questions/projects touched). If the union somehow comes back empty (vault genuinely had nothing), the empty-week escape in step 5 fires first and there is no write.
- **`links:`** — same set as `derived_from:` plus any third entities cited in body wiki-links (a person referenced in `# Highlights`, etc.). Mirrors insight/bridge note convention; the existing `dangling` linter walks this field.
- **Body sections** — fill per template: `# Week`, `# Focus (intended)`, `# Actual`, `# Goal movements`, `# Metric movements`, `# Highlights`, `# Next week framing`. The `# Next week framing` block is the critical compounding hinge — write it as a forward-claim the user can stand behind, because it becomes next recap's `focus:` verbatim. If the user wants to edit it before next recap, they can — git tracks the change.

### 4. Same-week collision check

`ls <vault>/recaps/recap-<YYYY>-W<WW>*.md 2>/dev/null` — if any file matches, default to **versioned**: write `recap-<YYYY>-W<WW>-2.md` (or `-3`, `-4` as needed). Original untouched. No prompt — the snapshot semantic means originals stay frozen, and rankers pick the latest via `ls recaps/recap-<YYYY>-W<WW>*.md | sort | tail -1`. Mirrors the `note-<today>-brainstorm-2.md` shape.

The user may explicitly ask for `overwrite` (RECONCILE — show diff, replace on confirm) or `append` (open existing, add `## Run 2 — <HH:MM>` section). Both are user-initiated and explicit; the agent never proposes them when the default versioned path is available.

### 5. No-padding / empty-week escape

If `goal_movements` is empty AND `metrics` is empty AND no in-week events exist AND no in-week question/project transitions exist → exit with, in the user's language:

> "Nothing in the vault moved last week — no recap to write. A short honest skip beats a padded snapshot."

**Stop.** No file. No commit. The skill ends here. Same precedent as `insight` §4 and `bridge` §4 — the no-padding rule applies uniformly across all ranker / synthesis skills.

### 6. Write and commit (ambient)

Write the file directly — no "Save this?" prompt. After commit, announce one line in chat: `записал [[recap-<YYYY>-W<WW>]]` (or in the user's language). Optionally surface `# Focus (intended)` vs `# Actual` inline so the user sees the week's framing without opening the file.

**Path:** `<vault>/recaps/recap-<YYYY>-W<WW>.md` (or `-2`/`-3` if versioned per §4).

```bash
git -C <vault> add recaps/recap-<YYYY>-W<WW>.md
git -C <vault> commit -q -m "add recap-<YYYY>-W<WW>"
```

For the versioned branch (which already passed the §4 default with no user pause): commit message is `add recap-<YYYY>-W<WW>-2`. For the explicit overwrite branch: `update recap-<YYYY>-W<WW>`. For the explicit append branch: `update recap-<YYYY>-W<WW>: append`.

### 7. Post-commit bookkeeping

For every entity-id in the just-committed recap's `links:` field, open that entity's file, set `last_surfaced: <today>` and `surfaced_in: recap` in frontmatter (overwriting any prior values), and stage it. Then run **one trailing commit** that batches all bumps:

```bash
git -C <vault> add <bumped files...>
git -C <vault> commit -q -m "chore: bump last_surfaced (<id-1>, <id-2>, ...)"
```

This is the ambient-bookkeeping exemption from D2 (`PERSONAOS.md §5 #9`) — agent rotation memory, not a fact. Do **not** announce the bump in chat; the user only sees the recap announcement from the primary commit. The freshly-created recap does not bump itself; it has no rotation history to manage on creation.

The bump feeds back into `bridge-relevance.md`'s `rotation_penalty` axis on the next bridge run AND into `insight-ranking.md`'s rotation curve — entities a recap just bumped score ~0 on rotation for the next 3 days, which is the right behaviour (don't re-quote what was just recapped).

### 8. Wrap up

Tell the user:

- The vault path of the new recap.
- That `# Next week framing` is now baked in as next recap's `focus:` source — they can edit the framing in the file at any time and the change carries forward automatically.
- The same-week re-run path (versioned filename, no prompt) so they aren't surprised if they `/recap` twice.

Do not push the vault to any remote. The vault is private.

## Invariants for this skill

- **Ambient writes.** No "Save this?" prompt. The skill writes the recap directly and announces in one line. Per `PERSONAOS.md §5 #1`.
- **Same-week collisions default to versioned filename, no prompt.** The original snapshot stays frozen; rankers pick latest via `ls | sort | tail -1`. Mirrors `note-<today>-brainstorm-2.md` shape. Overwrite and append are user-initiated only.
- **One fact-commit per run + one bookkeeping commit.** The recap is one semantic unit. The trailing `chore: bump last_surfaced (...)` commit is bookkeeping per `PERSONAOS.md §5 #9`, not a second fact — does not violate D2.
- **Read-only with respect to other entities.** Recap never mutates goals/metrics/events/questions/projects — only their `last_surfaced:` / `surfaced_in:` ambient bookkeeping. If the user reveals a new fact during the conversation, treat it as a separate REMEMBER/CONNECT through `chat` — do not fold it into the recap commit.
- **Always `source: inferred`, always non-empty `derived_from:`.** Recaps are agent-aggregated by definition. The synthesis in step 3 collects `derived_from:` by construction; the empty case fires the no-padding escape in step 5 first, so a recap with empty provenance can never reach the write step.
- **The agent never invents `focus:` from scratch.** Pull from the prior recap's `# Next week framing` body block. If no prior recap exists at all (first recap ever), write `focus: (no prior recap — first ever)` ambient — keep the recap flow uninterrupted. If a prior recap exists but its framing was skipped, ask the user one short question and write the answer verbatim; the honest fallback when they decline is "(no framing set last week)" — not invented prose.
- **Don't fabricate to fill blocks.** Empty `goal_movements: []` and empty `metrics: []` are honest. A recap with one bullet in `# Highlights` and three empty sections is fine. The no-padding rule is the same one `insight`, `bridge`, and `confront` already enforce.
- **No-padding empty-week escape.** If nothing moved, no file, no commit. A short honest skip beats a padded snapshot.
- **Frontmatter in English. Body in the user's language of choice.** Wiki-link IDs are always English slugs, even inside non-English prose. Per `PERSONAOS.md §8`.
- **Defaults stay implicit** (`PERSONAOS.md §5 #4`): `source: inferred` and a non-empty `derived_from:` are required and explicit (recap is an exception to the "implicit defaults" rule because both fields differ from the entity-default-source self-reported); `confidence:` is omitted unless not-`high`.
- **No permission gate on the skill.** Recaps surface aggregation, not judgement. If the `# Highlights` section tempts you toward "you said X but did Y" — soften, that's `confront`'s job behind a `permission-confront-<domain>`. Without an active matching permission, hold hard observations as soft questions per `PERSONAOS.md §9`.
- **No same-week re-bridge / re-insight cascade.** Running `/recap` does not auto-trigger `/bridge` or `/insight`. The user invokes those separately if they want a follow-up. Recap is its own ritual.
