# Algorithm: Confrontation threshold

The rule for deciding whether a stated-vs-actual gap is worth surfacing as a **direct confrontation** — phrasing that names the contradiction openly rather than holding it as a curious noticing. Used wherever the agent has detected such a gap and must decide whether to push.

**Current callers:** `confront` skill (per-domain confrontation pass over the entire vault). Future callers: scheduled batch confrontation engine when scheduling lands; the Compounding Engine when quarterly-delta phrasing needs the same threshold.

## Formula

```
score = gap × recency × time-since-last-mention
```

Multiplicative, not additive. A zero on any axis drops the candidate, regardless of the others. This is deliberate: each axis encodes a different failure mode, and one strong axis cannot rescue a zero on another.

- Zero gap → there's nothing to confront. Don't manufacture one.
- Zero recency → the activity is too old to challenge today; belongs in a quarterly review, not a confrontation.
- Zero time-since-last-mention → we just had this conversation; nagging breaks the trust contract.

## Permission gate (precondition, not an axis)

A candidate enters scoring **only if** an active `permission-confront-<domain>` matches the topic, per `PERSONAOS.md` §10. Match is case-insensitive substring against the user-supplied `domain` field. The permission must be **active** — the file exists and frontmatter has no `revoked:` key.

Without a matching active permission, the candidate is dropped at the gate, before any axis is scored. Confrontation without consent is the failure mode this whole layer exists to prevent.

## gap

Magnitude of contradiction between what the user **stated** and what the vault **shows**.

**Stated sources** (what counts as a commitment):
- `<vault>/values/value-*.md` — each file is one stated principle. `name:` plus body `# Statement` is the verbatim commitment; body `# Examples of violation` is precomputed gap evidence (user-named contradictions the consumer can use directly without re-deriving). **Legacy fallback** for pre-migration vaults: parse `profile/me.md` body `# Values` section, retained for backward compatibility.
- `profile/me.md` `# Biases` / `# Skills` body sections, with their citation quotes (these stay on the profile — only the value layer migrated to typed entities).
- Prior `brainstorm` notes' `# Next actions` blocks — promises the user made to themselves.

Casual mentions in arbitrary notes are **not** stated commitments. The user has to have framed the thing as a value, identity claim, or explicit next-action for it to count. This is intentionally narrow — confrontation on a passing remark is exactly the kind of overreach permissions exist to prevent.

**Observed sources:**
- Other `notes/*.md` — explicit mentions of activity, time spent, decisions made.
- Prior brainstorm `# Wins` and `# Misses` blocks — what actually happened by the user's own admission.
- `git -C <vault> log` — entity-level activity arc (which areas the user touched and which they didn't).

### Tests

- Direct contradiction (stated "X is #1", observed clearly opposite): full gap.
- Partial contradiction (stated value, observed mixed evidence): half gap.
- No clear opposing evidence (stated value, observed silence — neither confirming nor contradicting): zero gap. Silence is not contradiction; it might just mean the user didn't journal about it.

### Counter-examples

- ❌ "You said you value craft but I see no notes about it this month." Silence ≠ contradiction. Zero gap.
- ❌ "You once mentioned wanting to read more." A passing remark in a note is not a stated commitment. Doesn't enter the candidate set at all.
- ✅ "Profile lists `health` as a top value (`profile-me`); last 14 days of notes have repeated mentions of late-night work and skipped gym." Direct contradiction with concrete observed evidence.
- ✅ "Last brainstorm (`note-2026-04-08-brainstorm`) listed 'finish the proposal' as next-action #1; three weeks of notes since, no mention of the proposal at all." Explicit promise, explicit silence — silence about a *named action* is contradiction, unlike silence about a value.

## recency

How recent the contradicting activity is.

A confrontation about behavior from three months ago is not a confrontation; it's an archaeology session. The user can't change last quarter. They can change this week.

### Weights

- Last 7 days: full weight.
- 7–30 days: medium weight.
- 30–90 days: low weight.
- Older than 90 days: **zero**. The candidate is dropped, regardless of gap. Long-arc deltas belong in the future Compounding Engine (#10), not here.

### Tests

- Most observed evidence is from the last week → full recency.
- Mix of last-month and last-week evidence → medium-to-full, lean toward the most recent data point.
- All evidence older than 90 days → zero. Drop.

## time-since-last-mention

Decay over how recently this same gap was named — to keep confrontation from turning into nagging.

The agent reads prior `note-*-confrontation*.md` files and checks whether the current candidate matches an earlier one. Match key is qualitative — same domain, same stated source, same observed pattern in essence (not necessarily identical wording).

### Weights

- <7 days since last mention of the same gap: **zero**. Skip. The user just heard this; saying it again is harassment, not honesty.
- 7–30 days: half weight. The user has had time to act or not act; mentioning again is fair if the gap persists, but soften the tone.
- More than 30 days, or never mentioned: full weight.

### Tests

- A candidate matches a confrontation from yesterday → zero. Drop.
- A candidate matches a confrontation from three weeks ago, and the gap still holds → half. Surfaceable, but acknowledge the prior mention in the body.
- No prior matching confrontation, or the last matching one is two months old → full.

## Composition and floor

All three axes must clear a non-zero bar. The floor is qualitative — the agent is the scorer, in reasoning, before showing anything to the user. There is no numerical threshold to compute.

**No-padding rule.** If no candidate clears the floor on all three axes, the consumer **says so explicitly** rather than picks the best of a bad lot. Same rule as `insight-ranking.md`. A skill that produces no confrontation today is doing its job; a skill that fabricates one to feel useful is the failure mode.

## Calibration

The number of candidates above the floor depends on how many active permission-domains exist and how much contradicting activity sits in the vault. A reasonable consumer-side rule: **at most one confrontation per domain per run**, even if multiple gaps clear the floor inside one domain — pick the highest-scoring one. This prevents a single permission from generating a wall of attacks.

## Out of scope

These look adjacent but are **not** governed by this algorithm:

- `surprise × actionability × recency` — see [`insight-ranking.md`](insight-ranking.md). Different axes, different purpose (noticing vs. challenging).
- `importance × feasibility` — used by `brainstorm` to rank next-action candidates. Planning, not confronting.
- Quarterly/yearly delta phrasing — the Compounding Engine (Trello #10) will need its own scoring for "what changed about you over 90/365 days". Likely shares `gap` and `recency` axes but with very different weights and a different cadence rule. Extract when the second consumer is built.
- `rotation_penalty` (per `PERSONAOS.md §5 #9` and the [`insight-ranking.md`](insight-ranking.md) / [`bridge-relevance.md`](bridge-relevance.md) axis of the same name) — does **not** apply here. Confrontation cadence is governed by `time-since-last-mention` on month-scale (≥7d zero, 7–30d half, ≥30d full), which is the right signal for this skill: re-confronting on a recently-surfaced topic is harassment, not repetition. The `confront` skill still bumps `last_surfaced:` on cited entities for cross-skill rotation memory (so `insight` and `bridge` rankers can see what `confront` just said), but does not consume the field itself.
