# Skill: confront

**Invoke when:** the user asks the agent to "challenge me", "where am I lying to myself", "what am I avoiding", "confront me" — or any equivalent phrasing in any language for an explicit request for honest confrontation rather than observation. Frequency-agnostic — invoke on demand.

**Goal:** for every active `permission-confront-<domain>` in the vault, find stated-vs-actual gaps, score them with `gap × recency × time-since-last-mention`, and write the survivors above the floor as a single `note` with one git commit. Writes are ambient (`PERSONAOS.md §5 #1`) — no "Save this?" prompt. **At most one confrontation per domain.** If no candidate clears the threshold, say so honestly and write nothing. If no active confrontation permission exists at all, exit politely and offer to grant one — note that granting a permission is itself a gated operation per `PERSONAOS.md §5 #1`.

This skill follows the protocol in `PERSONAOS.md` (CLASSIFY → LOOKUP → BRANCH → COMMIT). It **only writes one file**: a confrontation note. Any new fact about a person/project/etc. that surfaces during the conversation is handled separately by the standard protocol — do not bundle it into the confrontation commit.

It differs from `brainstorm` and `insight`:

- `brainstorm` is a planning ritual; its hard-question is one opportunistic confrontation in a five-block weekly review.
- `insight` is a purely observational pass; confrontation phrasing is allowed only when a permission happens to be active for an observed domain, but it isn't the focus.
- `confront` is the dedicated confrontation pass — it runs **only** through active confrontation permissions, applies a stricter threshold, and produces nothing else. The "Confrontation" magic moment.

## Steps

### 1. LOOKUP active confrontation permissions

Read `<vault>/permissions/` and load every file. Filter to active `(mode=confront, domain=*)` pairs (no `revoked:` key in frontmatter, per `PERSONAOS.md` §10).

If **zero** active confrontation permissions exist, do **not** proceed. Tell the user, in their language:

> "You have no active confrontation permissions. Confrontation without explicit consent breaks trust — that's exactly the failure mode permissions exist for (`PERSONAOS.md` §10). Want to grant a `permission-confront-<domain>` for a specific topic? Then I can run `confront` on it."

Stop. The skill ends here. The user can grant a permission via `chat` (which routes the grant request through its gated permission flow per `chat/SKILL.md §4`), then re-invoke `confront`.

If at least one active permission exists, collect the list of `(domain, permission-entity-id)` pairs into reasoning context and proceed.

### 2. LOOKUP material per active domain

For each active `(domain, permission-id)` pair:

1. **Stated sources.** Iterate `<vault>/values/value-*.md` and read each in full — `name:` plus body `# Statement` is the verbatim commitment, body `# Examples of violation` is precomputed gap evidence the user has already named (use it directly rather than re-deriving the gap from raw activity). Then read `<vault>/profile/me.md` for the `# Biases` / `# Skills` body sections (these stay on the profile — only the value layer migrated). List `<vault>/notes/note-*-brainstorm*.md`, read every one, extract their `# Next actions` blocks. Filter all of this to entries plausibly relevant to the domain (case-insensitive substring + semantic relatedness — be conservative; a stated commitment must clearly bear on the domain). **Legacy fallback:** if `<vault>/values/` is empty or absent (a pre-migration vault), fall back to parsing `profile/me.md` body `# Values` section. Vaults with both layers are an in-flight migration — read both; the typed values take precedence on slug collision.
2. **Observed sources.** List `<vault>/notes/` and read every file whose `created` falls in the **last 90 days**. Older notes are too cold to ground a confrontation today (per `confrontation-threshold.md`). Also extract `# Wins` and `# Misses` blocks from any brainstorm notes inside the window.
3. **Prior confrontations.** List `<vault>/notes/note-*-confrontation*.md`, read every file. Extract `(domain, stated-source-id, observed-pattern)` tuples — these feed the `time-since-last-mention` axis.
4. **Activity arc.** Optionally `git -C <vault> log --since=90.days.ago --pretty=format:'%h %s'` to see which entities the user actually touched in the window. Useful for detecting silence about a named next-action.

Collect, in reasoning context, the entity IDs that will be referenced as `[[wiki-links]]` and the verbatim quotes ready to drop into stated/observed evidence blocks.

### 3. Generate candidates per domain (reasoning only, no writes)

For each active domain, draft 1–3 candidate confrontations. Each candidate is:

- a **stated** anchor: one stated source (profile or brainstorm) with a contiguous verbatim quote (≤2 sentences);
- an **observed** counter-evidence list: 1–3 notes from the last 90 days with contiguous verbatim quotes (≤2 sentences each);
- a **direct question** that names the gap — phrasing that's allowed because the permission is active for this domain;
- a reference to the **permission entity** itself (`[[permission-confront-<domain>]]`) so the audit trail is intact.

Casual mentions don't count as stated. If you can't find a stated commitment that clearly bears on the domain, the domain produces zero candidates this run — that's fine, move on.

### 4. Score — apply `confrontation-threshold.md`

Score each candidate using `gap × recency × time-since-last-mention` per `.personaos/algorithms/confrontation-threshold.md`. The skill **does not duplicate** the formula or its tests — read the algorithm file and apply it. In particular:

- **Permission gate** is a precondition, not an axis. By the time you're scoring, the gate has already passed (we're inside an active-permission domain).
- **Multiplicative floor.** A zero on any axis is an automatic drop.
- **Recency cliff.** Evidence older than 90 days → zero recency → drop.
- **Time-since-last-mention.** A matching prior confrontation within 7 days → zero → drop. Within 7–30 days → half score and acknowledge the prior mention in the body.

After scoring, take the **top 1 candidate per domain**. Multiple confrontations inside one domain in one run is harassment, not honesty. Across domains, take all that survive.

### 5. No-padding escape

If **no** candidate clears the floor in any domain, do not pick the best of a bad lot. Tell the user, in their language:

> "Nothing today rises to the level of an honest confrontation. Either the gap is too weak, or we just talked about it, or the data is too stale. Come back in a week."

**Stop.** No file. No commit. The skill ends here.

### 6. Same-day collision check

Before proposing the file, check whether `notes/note-<today>-confrontation.md` already exists.

If it does, ask the user which of the following they want:

1. **Append** — open the existing note and add a new section `## Run 2 — <HH:MM>` (or `Run 3`, …) at the end. The new confrontations become subsections of that run. RECONCILE-style update.
2. **Versioned** — write a new file `notes/note-<today>-confrontation-2.md` (or `-3`, …). The original stays untouched.
3. **Overwrite** — show a diff between the existing note and the new content, then replace. RECONCILE branch — only on explicit confirm.

If no collision, proceed straight to step 7.

### 7. Write and commit (ambient)

Write the file directly — no "Save this?" prompt. After commit, announce one line in chat: `записал [[note-<YYYY-MM-DD>-confrontation]]` (or in the user's language). Optionally surface the confrontation question(s) inline in the chat reply so the user receives the framing without opening the file.

**Path:** `<vault>/notes/note-<YYYY-MM-DD>-confrontation.md` (or `-2`/`-3` if versioned).

**Frontmatter:**

```yaml
---
id: note-<YYYY-MM-DD>-confrontation
type: note
title: Confrontation — <YYYY-MM-DD>
tags: [confrontation]
links: [<all entity-ids cited: profile-me, brainstorm-source-ids, observed-note-ids, permission-confront-* ids>]
created: <YYYY-MM-DD>
expires: never
source: inferred
---
```

`expires: never` is intentional — confrontation notes feed the `time-since-last-mention` axis on every future run; they must persist. `source: inferred` follows the same convention as `insight` and the onboarding-insight: the agent derived the framing, the user did not state it directly.

**Body** (render only the actual number of survivors — never pad to fill domains):

```markdown
# Period
Across the entire vault as of <YYYY-MM-DD>; observed evidence weighted to the last 90 days.

# Confrontations

## 1. <domain>
**Stated:** _"<contiguous verbatim quote, ≤2 sentences>"_ — [[stated-source-id]]

**Observed:**
- [[observed-note-id-1]] — _"<contiguous verbatim quote, ≤2 sentences>"_
- [[observed-note-id-2]] — _"<…>"_

**Question:** <direct confrontation, naming the gap openly — allowed because the permission below is active>

**Permission:** [[permission-confront-<domain>]]

## 2. <domain>
<…>
```

If the candidate has a half-weight `time-since-last-mention` (a similar prior confrontation between 7 and 30 days ago), open the **Question** with an acknowledgement: "We touched this on `<YYYY-MM-DD>` ([[note-<that-date>-confrontation]]) — bringing it back because the gap still holds."

Write and commit:

```bash
git -C <vault> add notes/note-<YYYY-MM-DD>-confrontation.md
git -C <vault> commit -q -m "add note-<YYYY-MM-DD>-confrontation"
```

For collision branches (which already passed user disambiguation in §6): `update note-<YYYY-MM-DD>-confrontation` (append/overwrite) or `add note-<YYYY-MM-DD>-confrontation-2` (versioned).

**Post-commit bookkeeping.** For every entity-id in the just-committed confrontation note's `links:` field (the stated source, the observed notes, the permission entity itself, and `profile-me` if cited), open that entity's file, set `last_surfaced: <today>` and `surfaced_in: confront` in frontmatter (overwriting any prior values), and stage it. Then run **one trailing commit** that batches all bumps:

```bash
git -C <vault> add <bumped files...>
git -C <vault> commit -q -m "chore: bump last_surfaced (<id-1>, <id-2>, ...)"
```

This is the ambient-bookkeeping exemption from D2 (`PERSONAOS.md §5 #9`) — agent rotation memory, not a fact. Do **not** announce the bump in chat; the user only sees the confrontation announcement from the primary commit. The bump lets `insight` and `bridge` rankers see what `confront` just cited and skip those entities for a few days. `confront`'s own scoring uses `time-since-last-mention` (per `confrontation-threshold.md`), not `last_surfaced:` — bumping is a service to the other rankers, not to itself.

### 8. Wrap up

Tell the user:
- The vault path of the new note.
- That `time-since-last-mention` will remember this run; the same gap won't be raised for at least 7 days, and will be softened for 30.
- Confrontation is a tool, not a default — if any framing felt unfair, revisit the relevant `permission-confront-<domain>` and adjust scope or revoke. The permission file is the lever.

Do not push the vault to any remote. The vault is private.

## Invariants for this skill

- **Ambient writes.** No "Save this?" prompt for the confrontation note. The skill writes directly and announces in one line. Per `PERSONAOS.md §5 #1`.
- **Skill-entry gate stays.** Without an active `permission-confront-<domain>`, the skill exits at §1 — this is not a write gate, it's a tone-license precondition (`PERSONAOS.md §10`).
- **Same-day collisions pause for disambiguation, not consent.** The three-option choice in §6 (Append / Versioned / Overwrite) is RECONCILE-style — semantic disambiguation that requires the user. Once chosen, the write is ambient.
- **One fact-commit per run.** The confrontation note is one semantic unit. A trailing `chore: bump last_surfaced (...)` commit is bookkeeping per `PERSONAOS.md §5 #9`, not a second fact — it does not violate D2.
- **Read-only with respect to other entities.** If the user reveals a new fact during the conversation, treat it as a separate REMEMBER/RECONCILE per the main protocol — do not fold it into the confrontation commit.
- **Permission-required, not permission-gated.** Without an active `permission-confront-<domain>` for the topic, a candidate doesn't enter scoring at all — not "softened to a question" as in `brainstorm` or `insight`. Different skill, stricter contract.
- **At most one confrontation per domain per run.** Multiple gaps inside one domain → pick the highest-scoring one; the rest wait for next run.
- **Cite the algorithm, do not restate it.** `confrontation-threshold.md` is the single source of truth for the formula, the axis weights, the recency cliff, and the time-since-last-mention decay. This skill applies the rule; it does not paraphrase it.
- **Verbatim quotes are verbatim.** Contiguous, ≤2 sentences each, no edits, no translation.
- **No-padding.** If nothing clears the floor, no file, no commit. A short honest output — or nothing at all — beats a padded one.
- **Frontmatter in English. Body in the user's language of choice.** Wiki-link IDs are always English slugs, even inside non-English prose.
