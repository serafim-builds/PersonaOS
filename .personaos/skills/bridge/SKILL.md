# Skill: bridge

**Invoke when:** the user asks the agent to "find bridges", "what am I not seeing across my goals", "what am I missing", "what have I forgotten", "find connections", or any explicit request to surface gaps between active goals and the rest of the vault — including non-English phrasings of the same intent. Frequency-agnostic — invoke on demand. Also invokable from `brainstorm` when its cross-domain block needs candidates (future wiring; not done in this card).

**Goal:** for every **active goal** in the vault, find candidate entities that share concepts but are not yet linked, score each `(anchor, candidate)` pair with `concept_overlap × actionability × recency_gap × rotation_penalty`, and write the **top 1–3 survivors above the floor** as a single `note` with one git commit. Writes are ambient (`PERSONAOS.md §5 #1`) — no "Save this?" prompt. If no candidate clears the floor, say so honestly and write nothing. If no active goals exist, exit politely and offer to create one.

This skill follows the protocol in `PERSONAOS.md` (CLASSIFY → LOOKUP → BRANCH → COMMIT). It **only writes one file**: a bridge note. Any new fact about a person/project/etc. that surfaces during the conversation is handled separately by the standard protocol — do not bundle it into the bridge commit. In particular, the skill does **not** auto-create CONNECT links between the goal and the bridged entities; that is a separate, ambient REMEMBER (or CONNECT) handled by `chat` if the user follows up — bridges propose, they don't mutate.

It differs from `brainstorm`, `insight`, and `confront`:

- `brainstorm` is a planning ritual; its single cross-domain block is one opportunistic bridge in a five-block weekly review.
- `insight` is a purely observational pass over the entire vault — surprising noticings, no goal anchor.
- `confront` names a stated-vs-actual contradiction under an active permission — judgement, not connection.
- `bridge` is the dedicated cross-domain pass — it runs **only** through active goals, applies a stricter precondition (the candidate must not already be linked), and produces nothing else. The "Bridge" magic moment.

## Anchor convention

An **active anchor** is a `goal` entity (`<vault>/goals/goal-<slug>.md`) whose **current** `state:` value is `active`. `state:` is timeline-typed (see `.personaos/schemas/_timeline.md`) — read either the scalar form (`state: active`) or the latest entry's value when the field is a timeline array (`state: [..., {from, value: active}]`). Goals whose current state is `done`, `abandoned`, or `paused` are skipped. The output bridge note still lives in `<vault>/notes/` (this skill writes a `note`, not another `goal`).

## Steps

### 1. LOOKUP active goals

List `<vault>/goals/` and read each file's frontmatter; keep those whose current `state:` is `active` (scalar `state: active`, or the latest entry's value when `state:` is a timeline array per `.personaos/schemas/_timeline.md`).

If **zero** active goals exist, do **not** proceed. Tell the user, in their language:

> "There are no active goals in the vault — bridge needs an anchor. Want me to help you create a `goal` entity with a meaningful `due:`? That's a single REMEMBER per the protocol — then you can call `bridge` again."

Stop. The skill ends here. The user can create a goal entity via `chat` (which captures it ambient), then re-invoke `bridge`.

If at least one active goal exists, collect the list of `(anchor-id, anchor-tags, anchor-links)` triples into reasoning context and proceed.

### 2. LOOKUP candidate entities per anchor

For each active goal, gather candidate entities from the rest of the vault.

1. **Read everything that could plausibly bridge.** List `<vault>/profile/`, `<vault>/people/`, `<vault>/notes/`, `<vault>/permissions/`, and the other goals in `<vault>/goals/`; read every file. Long-arc patterns are precisely the point — do not filter by date at this stage; recency is scored later, not gated here. Also load `<vault>/projects/*.md` (if the directory exists) — projects are **not** treated as candidates themselves, but their `members:` arrays contribute to the shared-project-membership signal in `concept_overlap` for goal-to-goal pairs (per `bridge-relevance.md`). Read each project's frontmatter to extract `members:` and `id:`.
2. **Drop the anchor itself.** A goal is not a candidate for its own bridge.
3. **Apply the precondition** from `bridge-relevance.md`: drop any candidate that is already linked to the anchor. Check all six sources — `anchor.links`, `[[candidate-id]]` in anchor body, `candidate.links`, `[[anchor-id]]` in candidate body, plus `anchor.edges` / `candidate.edges` referencing the other side. Already-connected pairs are not bridges.
4. **Compute overlap signals** per `bridge-relevance.md` — tag overlap, one-hop shared wiki-links, shared edge targets, and (for goal-to-goal pairs only) shared project membership computed from the `<vault>/projects/` files loaded in step 1. If all four signals are zero, drop now without scoring.
5. **For each surviving candidate**, also collect: most recent mention date (for `recency_gap`), candidate type and any next-action / `expires:` info (for `actionability`), and the verbatim quotes ready to drop into the bridge note as evidence.

Optionally run `git -C <vault> log --since=365.days.ago --pretty=format:'%h %s'` to confirm last-touched dates per entity when frontmatter `updated:` is missing.

### 3. Score — apply `bridge-relevance.md`

Score each surviving `(anchor, candidate)` pair using `concept_overlap × actionability × recency_gap × rotation_penalty` per `.personaos/algorithms/bridge-relevance.md`. The skill **does not duplicate** the formula or its tests — read the algorithm file and apply it. In particular:

- **Precondition is a gate, not an axis.** By the time you're scoring, you've already verified the candidate is not linked to the anchor.
- **Multiplicative floor.** A zero on any axis is an automatic drop.
- **No `goal` tag in concept_overlap.** The structural tag is excluded from signal counts; only topical tags (e.g. `sales`, `craft`) and one-hop links contribute.
- **Recency cliffs.** A candidate referenced in the last 7 days is zero on `recency_gap` for its type — already top-of-mind, no insight to add.

After scoring, take **at most 3 bridges total per run, ranked descending across all anchors**. Within a single anchor, the same candidate can only appear once. If two anchors produce equally strong bridges, prefer diversity — pick the strongest per anchor first, then fill.

### 4. No-padding escape

If **no** pair clears the floor on all four axes, do not pick the best of a bad lot. Tell the user, in their language:

> "No bridges today — either the concepts don't overlap, or what does overlap is already in your working set this week. Come back later or after another `brainstorm`."

**Stop.** No file. No commit. The skill ends here.

### 5. Same-bridge collision check

Before proposing the file, list `<vault>/notes/note-*-bridge*.md` and read each.

For every survivor from step 3, check whether the same `(anchor-id, candidate-id)` pair was proposed in a bridge note within the last 14 days. If it was, drop the survivor **unless** `recency_gap` has materially shifted (e.g. a person previously at "30–90 day" gap is now at "90–365 day", which changes the framing). When in doubt, drop and let the next run reconsider.

If after the collision check no survivors remain, fall back to step 4's no-padding escape.

### 6. Same-day file collision check

Check whether `notes/note-<today>-bridge.md` already exists.

If it does, ask the user which of the following they want:

1. **Append** — open the existing note and add a new section `## Run 2 — <HH:MM>` (or `Run 3`, …) at the end. The new bridges become subsections of that run. RECONCILE-style update.
2. **Versioned** — write a new file `notes/note-<today>-bridge-2.md` (or `-3`, …). The original stays untouched.
3. **Overwrite** — show a diff between the existing note and the new content, then replace. RECONCILE branch — only on explicit confirm.

If no collision, proceed straight to step 7.

### 7. Write and commit (ambient)

Write the file directly — no "Save this?" prompt. After commit, announce one line in chat: `записал [[note-<YYYY-MM-DD>-bridge]]` (or in the user's language). Optionally surface the bridge headlines inline so the user receives the framing without opening the file.

**Path:** `<vault>/notes/note-<YYYY-MM-DD>-bridge.md` (or `-2`/`-3` if versioned).

**Frontmatter:**

```yaml
---
id: note-<YYYY-MM-DD>-bridge
type: note
title: Bridge — <YYYY-MM-DD>
tags: [bridge]
links: [<all entity-ids cited in body: every anchor-id, every candidate-id, and any third-entity-id used as a one-hop shared link>]
created: <YYYY-MM-DD>
expires: never
source: inferred
---
```

`expires: never` is intentional — bridge notes feed the same-bridge collision check on every future run and are part of the longitudinal record. `source: inferred` follows `insight` and `confront` conventions: the agent derived the framing, the user did not state it directly.

When a bridge fires on a goal-to-goal pair where shared project membership contributed to `concept_overlap` (per `bridge-relevance.md` signal #4), add the project-id(s) to `links:` as a shared third entity (parallel to one-hop shared wiki-links). The bookkeeping pass below then bumps the project's `last_surfaced:` too.

**Body** (render only the actual number of survivors — never pad to fill three):

```markdown
# Period
Across the entire vault as of <YYYY-MM-DD>.

# Bridges

## 1. <[[candidate-id]]> ↔ <[[anchor-id]]>
<one or two sentences phrased as a soft invitation, naming the shared concepts and the gap — e.g. "[[person-anna-k]] has a `sales-coaching` skill, [[goal-hire-sales-q3]] is open, last mention 4 months ago.">

**Shared concepts:**
- tags: `<comma-separated overlapping tags>`
- one-hop links: [[<shared-third-entity-1>]], [[<shared-third-entity-2>]] (omit line if none)

**Evidence:**
- [[anchor-id]] — _"<contiguous verbatim quote from the anchor, ≤2 sentences>"_
- [[candidate-id]] — _"<contiguous verbatim quote from the candidate, ≤2 sentences>"_

## 2. <…>
<…>

## 3. <…>
<…>
```

If the candidate has a half-weight `recency_gap` shift after a prior bridge run (per step 5), open the line with an acknowledgement: "Raised this bridge on `<YYYY-MM-DD>` ([[note-<that-date>-bridge]]) — returning because <person> is now even further out / the goal has shifted / …".

Write and commit:

```bash
git -C <vault> add notes/note-<YYYY-MM-DD>-bridge.md
git -C <vault> commit -q -m "add note-<YYYY-MM-DD>-bridge"
```

For collision branches (which already passed user disambiguation in §6): `update note-<YYYY-MM-DD>-bridge` (append/overwrite) or `add note-<YYYY-MM-DD>-bridge-2` (versioned).

**Post-commit bookkeeping.** For every entity-id in the just-committed bridge note's `links:` field (every anchor, every candidate, and any one-hop shared third entities cited as "Shared concepts"), open that entity's file, set `last_surfaced: <today>` and `surfaced_in: bridge` in frontmatter (overwriting any prior values), and stage it. Then run **one trailing commit** that batches all bumps:

```bash
git -C <vault> add <bumped files...>
git -C <vault> commit -q -m "chore: bump last_surfaced (<id-1>, <id-2>, ...)"
```

This is the ambient-bookkeeping exemption from D2 (`PERSONAOS.md §5 #9`) — agent rotation memory, not a fact. Do **not** announce the bump in chat; the user only sees the bridge announcement from the primary commit. The bump feeds back into `bridge-relevance.md`'s `rotation_penalty` axis on the next run — the same `(anchor, candidate)` pair won't surface again until the penalty decays (≈7 days), independent of the explicit 14-day same-bridge collision check in §5.

### 8. Wrap up

Tell the user:

- The vault path of the new note.
- That the bridge **does not** auto-link the entities — if they want the connection persisted in the graph, the next move is a small CONNECT through `chat` (e.g. "связать [[anchor-id]] и [[candidate-id]]"), which writes ambient.
- That the same `(anchor, candidate)` pair won't be proposed again for at least 14 days unless the recency picture meaningfully shifts.

Do not push the vault to any remote. The vault is private.

## Invariants for this skill

- **Ambient writes.** No "Save this?" prompt. The skill writes the bridge note directly and announces in one line. Per `PERSONAOS.md §5 #1`.
- **Skill-entry gate stays.** Without active goals, the skill exits at §1 — this is not a write gate, it's an anchor precondition (bridges need an anchor to bridge from).
- **Same-day collisions pause for disambiguation, not consent.** The three-option choice in §6 (Append / Versioned / Overwrite) is RECONCILE-style — semantic disambiguation that requires the user. Once chosen, the write is ambient.
- **One fact-commit per run.** The bridge note is one semantic unit. A trailing `chore: bump last_surfaced (...)` commit is bookkeeping per `PERSONAOS.md §5 #9`, not a second fact — it does not violate D2.
- **Read-only with respect to other entities.** If the user reveals a new fact during the conversation, treat it as a separate REMEMBER/RECONCILE per the main protocol — do not fold it into the bridge commit.
- **Never auto-link the bridged pair.** Persisting the connection is a separate, confirmed REMEMBER on the link. The bridge note is a *proposal*, not a graph mutation.
- **Top 1–3 total per run, ranked descending. Fewer is fine. Zero means no write at all.**
- **Cite the algorithm, do not restate it.** `bridge-relevance.md` is the single source of truth for the formula, the precondition, the axis weights, and the bucket boundaries. This skill applies the rule; it does not paraphrase it.
- **Verbatim quotes are verbatim.** Contiguous, ≤2 sentences each, no edits, no translation.
- **No-padding.** If nothing clears the floor, no file, no commit. A short honest output — or nothing at all — beats a padded one.
- **No permission gate.** Bridges surface gaps without judgement. Confrontation phrasing belongs to `confront`; if the bridge framing tempts you toward "you should have known about this" — soften, that's not the tone of this skill.
- **Frontmatter in English. Body in the user's language of choice.** Wiki-link IDs are always English slugs, even inside non-English prose.
