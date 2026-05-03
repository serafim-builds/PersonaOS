# Skill: brainstorm

**Invoke when:** the user asks to "brainstorm", "brain dump", "review my week/day", or any ad-hoc reflection request ("let's reflect", "what should I focus on next", "sort out what I've got going on" — or equivalent in any language). Frequency-agnostic — invoke on demand, whether daily, weekly, or once a quarter.

**Goal:** read the vault for a chosen review period, synthesize a five-block reflection (wins, misses, cross-domain insight, ranked next actions, hard question), and write the result as a single `note` with one git commit. Writes are ambient (`PERSONAOS.md §5 #1`) — no "Save this?" prompt; the agent writes and announces in one line. Same-day collisions are RECONCILE-style and surface a diff for user disambiguation.

This skill follows the protocol in `PERSONAOS.md` (CLASSIFY → LOOKUP → BRANCH → COMMIT). The skill **only writes one file**: a brainstorm note. Any new fact about a person/project/etc. that surfaces during the conversation is handled separately by the standard protocol — do not bundle it into the brainstorm commit.

## Steps

### 1. Resolve the review period

Ask the user which window to review. Offer four options (in their language of choice):

- Since the last brainstorm note (default if one exists)
- Last 7 days
- Last 24 hours
- Custom — user supplies a start date

**Default fallback:** look for the most recent file matching `notes/note-*-brainstorm*.md`. If found, propose "since `<that-date>`". If none, propose "last 7 days".

State the chosen window explicitly before moving on. It will be recorded in the note's `# Period` section.

### 2. LOOKUP

Read the vault to ground the synthesis. Do not synthesize from memory.

1. Read `<vault>/profile/me.md` in full.
2. List `<vault>/people/` and `<vault>/notes/`. Read every file whose `created` or `updated` falls inside the review window. For people, also read any file whose body or `links:` references entities touched in the window.
3. Read the most recent prior brainstorm note (if any) — its `# Next actions` block becomes the baseline for "what was promised vs what happened".
4. Optionally run `git -C <vault> log --since=<start-date> --pretty=format:'%h %s'` to see which entities the user actually touched in the window.
5. List `<vault>/permissions/` and read every file. Filter to **active** permissions (no `revoked:` key in frontmatter). Collect the active `(mode, domain)` pairs into reasoning context — they gate the Hard Question phrasing in §3 (`PERSONAOS.md` §10).

Collect, in your reasoning context, the entity IDs that will be referenced as `[[wiki-links]]` in the body.

### 3. Synthesize five blocks

Produce all five blocks before showing anything to the user. Then present the proposed note in one piece (step 4).

**Wins** — three concrete pluses from the period. Anchor each to an entity (`[[person-...]]`, `[[note-...]]`, or `[[profile-me]]`) when possible. Wins should be specific, not generic ("shipped X with Anna" beats "made progress").

**Misses & diagnosis** — three concrete things that didn't happen, or happened badly. For each, attempt a single-sentence diagnosis: was it time, motivation, a blocker, missing information, or something else? If you can't tell, say "diagnosis unclear" — do not invent one.

**Cross-domain insight** — exactly one observation that connects entities from at least two different domains via the wiki-link graph (e.g. a person + a goal, a skill + a journal pattern). Selection criterion: see `.personaos/algorithms/insight-ranking.md`. If no qualifying observation exists, say so explicitly — do not pad.

**Next actions** — five ranked candidate actions for the upcoming period. Each item should reference a related entity (`[[entity-id]]`) when one exists. Rank by importance × feasibility for the user's current context, not by recency.

**Hard question** — one open question. Phrasing depends on active permissions collected in §2 step 5.

- **Default (no matching `permission-confront-*`)**: phrase as a curious noticing, not a confrontation.
  - Acceptable: "Three of the last four wins involved [[person-...]]. Worth thinking about why?"
  - Acceptable: "You named X as a priority three weeks ago and haven't mentioned it since. Is it still alive?"
- **With an active `permission-confront-<domain>` matching the topic** (case-insensitive substring against the user-supplied `domain` string): confrontation phrasing is permitted — name the gap directly, hold the user to a stated commitment, cite the active permission's wiki-link if helpful.
  - Acceptable (with `permission-confront-health` active): "You said health was #1 but logged zero gym time this week. What changed? — [[permission-confront-health]]"

If the topic has no matching active permission, stay soft regardless of how strong the data is. Do not infer permissions from older notes or stated values; only an active `permission` file counts (`PERSONAOS.md` §10).

If nothing in the data warrants a hard question this run, say "no hard question this round" rather than fabricating one.

### 4. Same-day collision check

Before proposing the file, check whether `notes/note-<today>-brainstorm.md` already exists.

If it does, ask the user which of the following they want:

1. **Append** — open the existing note and add a new section `## Run 2 — <HH:MM>` (or `Run 3`, …) at the end. The five blocks become subsections of that run. This is a RECONCILE-style update.
2. **Versioned** — write a new file `notes/note-<today>-brainstorm-2.md` (or `-3`, …). The original stays untouched.
3. **Overwrite** — show a diff between the existing note and the new content, then replace. RECONCILE branch — only on explicit confirm.

If no collision, proceed straight to step 5.

### 5. Write and commit (ambient)

Write the file directly — no "Save this?" prompt. After commit, announce one line in chat: `записал [[note-<YYYY-MM-DD>-brainstorm]]` (or in the user's language). The user reads the body in the file or via the optional inline summary in §6.

**Path:** `<vault>/notes/note-<YYYY-MM-DD>-brainstorm.md` (or `-2`/`-3` if versioned).

**Frontmatter:**

```yaml
---
id: note-<YYYY-MM-DD>-brainstorm
type: note
title: Brainstorm — <YYYY-MM-DD>
tags: [brainstorm]
links: [<entity-ids referenced in body>]
created: <YYYY-MM-DD>
expires: never
---
```

`expires: never` is intentional — brainstorm notes compound over time and feed future longitudinal reviews. This is a legitimate override of the 30-day TTL default per `PERSONAOS.md` §7. If the user prefers a different value, honour it.

**Body:**

```markdown
# Period
<one line: chosen window, e.g. "since last brainstorm 2026-04-22" or "last 7 days">

# Wins
1. ... — [[entity-id]]
2. ...
3. ...

# Misses
1. ... — _diagnosis: ..._
2. ... — _diagnosis: ..._
3. ... — _diagnosis: ..._

# Cross-domain insight
<one paragraph linking entities from ≥2 domains via [[wiki-links]]>

# Next actions
1. ... — [[entity-id]]
2. ...
3. ...
4. ...
5. ...

# Hard question
<one open question, softened framing>
```

Write and commit:

```bash
git -C <vault> add notes/note-<YYYY-MM-DD>-brainstorm.md
git -C <vault> commit -q -m "add note-<YYYY-MM-DD>-brainstorm"
```

For collision branches (which already passed user disambiguation in §4): `update note-<YYYY-MM-DD>-brainstorm` (append/overwrite) or `add note-<YYYY-MM-DD>-brainstorm-2` (versioned).

**Post-commit bookkeeping.** For every entity-id in the just-committed brainstorm note's `links:` field (referenced from the Wins / Misses / Cross-domain insight / Next actions / Hard question blocks), open that entity's file, set `last_surfaced: <today>` and `surfaced_in: brainstorm` in frontmatter (overwriting any prior values), and stage it. Then run **one trailing commit** that batches all bumps:

```bash
git -C <vault> add <bumped files...>
git -C <vault> commit -q -m "chore: bump last_surfaced (<id-1>, <id-2>, ...)"
```

This is the ambient-bookkeeping exemption from D2 (`PERSONAOS.md §5 #9`) — agent rotation memory, not a fact. Do **not** announce the bump in chat; the user only sees the brainstorm announcement from the primary commit. The bump lets `insight` and `bridge` rankers down-weight entities the brainstorm just cited, so subsequent skills don't redundantly re-surface them.

### 6. Wrap up

Tell the user:
- The vault path of the new note.
- How to read it later (`cat <path>`, or open the vault in Obsidian / Cursor / any markdown editor).
- That the next actions are now part of the graph and the next brainstorm will diff against them.

Do not push the vault to any remote. The vault is private.

## Invariants for this skill

- **Ambient writes.** No "Save this?" prompt. The skill writes the brainstorm note directly and announces in one line. Per `PERSONAOS.md §5 #1`.
- **Same-day collisions pause for disambiguation, not consent.** The three-option choice in §4 (Append / Versioned / Overwrite) is RECONCILE-style — semantic disambiguation that requires the user. Once chosen, the write is ambient.
- **One fact-commit per run.** The brainstorm note is one semantic unit. Do not piggyback unrelated edits. A trailing `chore: bump last_surfaced (...)` commit is bookkeeping per `PERSONAOS.md §5 #9`, not a second fact — it does not violate D2.
- **Read-only with respect to other entities.** If the user reveals a new fact about a person, project, or themselves during the conversation, treat it as a separate REMEMBER/RECONCILE per the main protocol — do not fold it into the brainstorm commit.
- **Hard question stays a question.** Confrontation phrasing requires an active `permission-confront-<domain>` matching the topic (`PERSONAOS.md` §10). Without it, a curious noticing is fine; an accusation is not.
- **Frontmatter in English. Body in the user's language of choice.** Wiki-link IDs are always English slugs, even inside non-English prose.
- **Don't fabricate to fill blocks.** If wins are short, say so. If there's no cross-domain insight, say "none this round". A short honest brainstorm beats a padded one.
