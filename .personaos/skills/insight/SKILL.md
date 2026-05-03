# Skill: insight

**Invoke when:** the user asks the agent to "show me what you see", "mirror what you see", "find patterns", "what stands out", "give me an insight" — or any equivalent phrasing in any language for an open-ended request for observation without a planning ritual. Frequency-agnostic — invoke on demand. The card framing ("weekly batch pass") is a habit the user keeps, not a schedule the agent enforces.

**Goal:** read the entire vault, generate candidate observations, rank them with `surprise × actionability × recency × rotation_penalty`, and write the **top 1–3 survivors above the floor** as a single `note` with one git commit. Writes are ambient (`PERSONAOS.md §5 #1`) — no "Save this?" prompt. If no candidate clears the floor, say so honestly and write nothing.

This skill follows the protocol in `PERSONAOS.md` (CLASSIFY → LOOKUP → BRANCH → COMMIT). It **only writes one file**: an insight note. Any new fact about a person/project/etc. that surfaces during the conversation is handled separately by the standard protocol — do not bundle it into the insight commit.

It differs from `brainstorm` in scope and intent:

- `brainstorm` is a planning ritual over a chosen review window — wins, misses, exactly one cross-domain insight, ranked next actions, a hard question.
- `insight` is purely observational over the **entire vault** — only the 1–3 strongest noticings, no plans, no actions, no diagnosis. The "Mirror" magic moment.

## Steps

### 1. LOOKUP (entire vault)

Read the vault in full to ground the synthesis. Do not synthesize from memory.

1. Read `<vault>/profile/me.md` in full.
2. List `<vault>/people/` and read every file.
3. List `<vault>/notes/` and read every file. Long-running patterns are precisely the point — do not filter by date.
4. List `<vault>/permissions/` and read every file. Filter to **active** permissions (no `revoked:` key in frontmatter). Collect the active `(mode, domain)` pairs into reasoning context — they gate confrontation phrasing in §3 (`PERSONAOS.md` §10).
5. Optionally run `git -C <vault> log --oneline | head -50` to surface long-arc activity.

If the vault is EMPTY (no `profile/me.md`) or MINIMAL (profile only, no story-notes, no other entities), do **not** proceed. Tell the user: "the vault is too thin for an honest insight pass — try `onboard` or accumulate a few `brainstorm` runs first." Stop here. No write.

Collect, in your reasoning context, the entity IDs that will be referenced as `[[wiki-links]]` and the verbatim quotes that will appear as evidence.

### 2. Generate candidates (reasoning only, no writes)

Brainstorm a small set of candidate observations — aim for 5–10, not a final list. Each candidate must:

- be expressible as one or two sentences, default phrasing **soft question** (curious noticing);
- cite **≥2 entities** as `[[wiki-links]]` from at least two different domains (a person + a goal-shaped note, a value + a week-shape note, a regret-story + a current note, etc.);
- have one **contiguous verbatim quote** (≤2 sentences) per cited source, ready to drop into the evidence block.

Bias toward observations that span **time** as well as domain — onboarding-stories vs recent notes, an old commitment vs a current pattern. That's where the "Mirror" weight lives.

### 3. Rank — apply `insight-ranking.md`

Score each candidate using `surprise × actionability × recency × rotation_penalty` per `.personaos/algorithms/insight-ranking.md`. The skill **does not duplicate** the formula or its tests — read the algorithm file and apply it. In particular:

- **No-echo rule.** Drop any candidate that just restates a pattern the user named themselves in their own words. Cite-with-multiple-sources or pick another observation.
- **Floor (multiplicative).** A zero on any axis is an automatic drop, regardless of the others. All four must be non-zero.
- **Permission gate on actionability.** Confrontation phrasing ("you said X but did Y") requires an **active** `permission-confront-<domain>` for the topic, matched case-insensitive substring against the `domain` field. Without one, soften to a curious noticing or drop the candidate.
- **Recency cliff.** A pattern whose youngest contributing signal is >365 days old is **zero** on `recency` — surface as a Compounding Engine concern (future skill), not as an `insight` today.

Sort survivors by score descending. Take the **top 1–3**. Fewer is fine. More is not.

### 4. No-padding escape

If **no** candidate clears the floor on all four axes, do not pick the best of a bad lot. Tell the user, in their language:

> "Nothing in the vault clears the floor on all four axes today. A short honest output beats a padded one — try again after a `brainstorm` or two, or once more material has accumulated."

**Stop.** No file. No commit. The skill ends here.

### 5. Same-day collision check

Before proposing the file, check whether `notes/note-<today>-insight.md` already exists.

If it does, ask the user which of the following they want:

1. **Append** — open the existing note and add a new section `## Run 2 — <HH:MM>` (or `Run 3`, …) at the end. The new insights become subsections of that run. RECONCILE-style update.
2. **Versioned** — write a new file `notes/note-<today>-insight-2.md` (or `-3`, …). The original stays untouched.
3. **Overwrite** — show a diff between the existing note and the new content, then replace. RECONCILE branch — only on explicit confirm.

If no collision, proceed straight to step 6.

### 6. Write and commit (ambient)

Write the file directly — no "Save this?" prompt. After commit, announce one line in chat: `записал [[note-<YYYY-MM-DD>-insight]]` (or in the user's language). Optionally surface the headlines inline in the chat reply so the user sees the noticings without opening the file.

**Path:** `<vault>/notes/note-<YYYY-MM-DD>-insight.md` (or `-2`/`-3` if versioned).

**Frontmatter:**

```yaml
---
id: note-<YYYY-MM-DD>-insight
type: note
title: Insight — <YYYY-MM-DD>
tags: [insight]
links: [<entity-ids cited in body>]
derived_from: [<entity-ids cited in body>]
created: <YYYY-MM-DD>
expires: never
source: inferred
---
```

`expires: never` is intentional — insight notes are longitudinal artefacts and feed future passes. `source: inferred` follows the same convention as the onboarding-insight note in `onboard` §5f: the agent derived the observation, the user did not state it directly. `derived_from:` is mandatory **and non-empty** because `source: inferred` requires it (per [`_provenance.md`](../../schemas/_provenance.md)) — list every entity id whose verbatim quote appears in the body's `# Evidence:` block. The set is the same as `links:`'s entity-bearing slice; both lists travel together.

**Body** (render only the actual number of survivors — never pad to three):

```markdown
# Period
Across the entire vault as of <YYYY-MM-DD>.

# Insights

## 1. <one-line headline of the observation>
<one or two sentences phrased as a soft question, with [[wiki-links]] to the cited entities>

**Evidence:**
- [[entity-id-1]] — _"<contiguous verbatim quote, ≤2 sentences>"_
- [[entity-id-2]] — _"<contiguous verbatim quote, ≤2 sentences>"_

## 2. <…>
<…>

## 3. <…>
<…>
```

Write and commit:

```bash
git -C <vault> add notes/note-<YYYY-MM-DD>-insight.md
git -C <vault> commit -q -m "add note-<YYYY-MM-DD>-insight"
```

For collision branches (which already passed user disambiguation in §5): `update note-<YYYY-MM-DD>-insight` (append/overwrite) or `add note-<YYYY-MM-DD>-insight-2` (versioned).

**Post-commit bookkeeping.** For every entity-id in the just-committed insight note's `links:` field, open that entity's file, set `last_surfaced: <today>` and `surfaced_in: insight` in frontmatter (overwriting any prior values), and stage it. Then run **one trailing commit** that batches all bumps:

```bash
git -C <vault> add <bumped files...>
git -C <vault> commit -q -m "chore: bump last_surfaced (<id-1>, <id-2>, ...)"
```

This is the ambient-bookkeeping exemption from D2 (`PERSONAOS.md §5 #9`) — agent rotation memory, not a fact. Do **not** announce the bump in chat; the user only sees the insight announcement from the primary commit. Skip silently if the insight cited zero entities (shouldn't happen given §2's "≥2 entities" rule, but be defensive). The bump exists so that the next `insight` / `bridge` / `chat` run sees these entities as freshly-surfaced and applies the rotation penalty per `insight-ranking.md` and `bridge-relevance.md`.

### 7. Wrap up

Tell the user:
- The vault path of the new note.
- How to read it later (`cat <path>`, or open the vault in any markdown editor).
- That a short list is honest, not under-delivered — the floor was applied. If three insights felt like too few, the answer is more material in the vault, not a looser ranker.

Do not push the vault to any remote. The vault is private.

## Invariants for this skill

- **Ambient writes.** No "Save this?" prompt. The skill writes the insight note directly and announces in one line. Per `PERSONAOS.md §5 #1`.
- **Same-day collisions pause for disambiguation, not consent.** The three-option choice in §5 (Append / Versioned / Overwrite) is RECONCILE-style — semantic disambiguation that requires the user. Once chosen, the write is ambient.
- **One fact-commit per run.** The insight note is one semantic unit. A trailing `chore: bump last_surfaced (...)` commit is bookkeeping per `PERSONAOS.md §5 #9`, not a second fact — it does not violate D2.
- **Read-only with respect to other entities.** If the user reveals a new fact about a person, project, or themselves during the conversation, treat it as a separate REMEMBER/RECONCILE per the main protocol — do not fold it into the insight commit.
- **Top 1–3, never more. Fewer is fine. Zero means no write at all.**
- **Cite the algorithm, do not restate it.** `insight-ranking.md` is the single source of truth for `surprise × actionability × recency × rotation_penalty`, no-echo, no-padding, the permission-gated actionability clause, the recency cliff, and the rotation curve. This skill does not paraphrase those rules — it applies them.
- **Verbatim quotes are verbatim.** Contiguous, ≤2 sentences each, no edits, no translation.
- **Inferred writes carry `derived_from:`.** Every insight note has `source: inferred` plus a non-empty `derived_from:` listing the cited entity ids (the same set the body `# Evidence:` block quotes). See [`_provenance.md`](../../schemas/_provenance.md). The §2 floor ("≥2 entities cited") makes this trivially satisfiable; if for some reason the chain is empty, the candidate failed `surprise × actionability` and should already have been dropped at §3.
- **Confrontation requires permission.** Without an active `permission-confront-<domain>` matching the topic, stay soft regardless of how strong the data is (`PERSONAOS.md` §10).
- **Frontmatter in English. Body in the user's language of choice.** Wiki-link IDs are always English slugs, even inside non-English prose.
- **Don't fabricate to fill blocks.** A short honest output — or nothing at all — beats a padded one.
