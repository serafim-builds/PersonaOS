# Algorithm: Bridge relevance

The rule for deciding which (anchor, candidate) entity pairs the agent surfaces as **bridges** — entities that share concepts with an active anchor but are **not yet connected to it via the wiki-link graph**. Used wherever the agent has detected such gap-pairs and must decide which (if any) are worth the user's attention.

**Current callers:** `bridge` skill (per-anchor cross-domain pass over the entire vault). Future callers: `brainstorm` (cross-domain block) when its scoring is unified with this rule; the Compounding Engine (#10) if quarterly bridges need their own cadence.

## What is a bridge

An anchor is an entity the user is actively oriented toward — a goal, a value with an open commitment, an active permission domain. The only currently modeled anchor is a `goal` entity with `state: active` (see `PERSONAOS.md` §3). Other anchor types may join later without changing the formula.

A **bridge** is a pair `(anchor, candidate)` such that:

- the candidate is **not** already wired to the anchor (via any of: `anchor.links`, body `[[candidate-id]]` in the anchor, `candidate.links`, body `[[anchor-id]]` in the candidate, `anchor.edges` referencing the candidate, or `candidate.edges` referencing the anchor — see precondition below);
- the candidate **shares concepts** with the anchor through tag overlap, one-hop shared wiki-links, and/or shared `edges:` targets.

The user can't see bridges by themselves because they're inside their own life — the value is precisely in the agent's outside view.

## Formula

```
score = concept_overlap × actionability × recency_gap × rotation_penalty
```

Multiplicative, not additive. A zero on any axis drops the candidate, regardless of the others. This is deliberate: each axis encodes a different failure mode, and one strong axis cannot rescue a zero on another.

- Zero concept_overlap → there is no bridge to build; it's just two unrelated entities. Don't manufacture one.
- Zero actionability → trivia. The user can't do anything with this in the near term.
- Zero recency_gap → either the candidate is already top-of-mind (no insight to add) or so cold it's faded out of life (not actionable as a bridge today).
- Zero rotation_penalty → the agent already proposed this candidate as a bridge in this session or yesterday's run; surfacing it again is repetition, not bridging.

Note that `recency_gap` and `rotation_penalty` push in **opposite directions on different signals**: `recency_gap` rewards entities the user has forgotten (high gap = good), while `rotation_penalty` punishes entities the agent recently quoted (low penalty = bad). A candidate the user hasn't thought about for 6 months but that the agent surfaced as a bridge yesterday is `recency_gap = high × rotation_penalty = 0` → drop. Both axes apply independently; both multiply.

## Precondition (not an axis)

The candidate must **not** already be linked to the anchor. Already-connected pairs are dropped at the gate, before any axis is scored. Bridges are about *gaps* — surfacing a connection the user already wrote down would just be theatre.

The check is symmetric and considers six sources:

1. `anchor.links` frontmatter array contains `candidate.id`.
2. Anchor body contains `[[candidate-id]]`.
3. `candidate.links` frontmatter array contains `anchor.id`.
4. Candidate body contains `[[anchor-id]]`.
5. `anchor.edges` contains an entry with target `candidate.id` (any type).
6. `candidate.edges` contains an entry with target `anchor.id` (any type).

Any one match → drop at precondition.

## concept_overlap

Strength of shared signal between anchor and candidate. Four deterministic signals contribute:

- **Tag overlap.** Count of slugs in `anchor.tags` ∩ `candidate.tags`. Topical tags only — entity-type names should not appear in `tags:`.
- **One-hop shared wiki-links.** Count of entity IDs `X` such that both anchor and candidate reference `X` (via either frontmatter `links:` or body `[[X]]`), and `X` is neither the anchor nor the candidate. The shared third entity is the implicit topical cluster.
- **Shared edge targets.** Count of entity IDs `X` such that both `anchor.edges` and `candidate.edges` contain an entry whose target is `X`, and `X` is neither the anchor nor the candidate. Edge type need not match — co-pointing at the same target is itself the structural signal. Counts each shared target once even if multiple edges reference it.
- **Shared project membership.** Count of `project-*` files whose `members:` array contains both `anchor.id` and `candidate.id`, where both are `goal-*` ids. Counts each shared project once even if the user has multiple overlapping projects. Only fires for goal-to-goal pairs — projects do not bridge non-goal candidates; when the candidate is not a `goal-*` id, this signal contributes zero. The strongest cluster signal: explicit user-declared grouping outranks accidental tag overlap or shared mentions.

The four signals are summed into a total signal count, then bucketed:

- 0 shared signals → **zero**. Drop at this axis.
- 1 shared signal → **low**.
- 2 shared signals → **medium**.
- 3+ shared signals → **high**.

When two pairs tie on raw signal count, prefer in this order: (a) more shared project memberships, (b) more shared edge targets, (c) more shared one-hop links, (d) more shared tags. Project membership is the strongest because it's an explicit user-declared cluster; edges encode structural intent; links may be casual mentions; tags are topical and drift-prone.

Body-text keyword overlap is **not** used — too noisy, too non-deterministic. Reconsider only after tag, one-hop, edge, and project signals prove insufficient on real vaults.

### Tests

- Anna (`tags: [sales, mentor]`) × goal `goal-hire-sales-q3` (`tags: [sales, hiring]`) → 1 shared tag (`sales`) → low. If both also link to `[[note-2026-q3-strategy]]` → 2 signals → medium.
- Climbing buddy (`tags: [climbing, friends]`) × goal `goal-hire-sales-q3` (`tags: [sales, hiring]`) → zero overlap → drop.
- Note about a sales conference (`tags: [sales, event]`, links: `[note-2026-q3-strategy]`) × goal that also links `[note-2026-q3-strategy]` → 1 tag + 1 shared link = 2 signals → medium.
- Two goals (`goal-api-rewrite`, `goal-hire-junior-backend`) with no shared tags, links, or edges. Without project: 0 signals → drop. With `project-platform-rework.md` listing both in `members:`: 1 signal → low. Add a shared `[[note-q3-strategy]]` link → 2 signals → medium.

## actionability

Whether the bridged candidate is something the user can plausibly act on within ~1 week.

The semantics depend on the candidate's type:

- **Person.** Last contact (most recent mention or `updated:` date) within 12 months → high. 12–24 months → low (relationship may be too cold to revive cleanly). Older or no contact ever → zero.
- **Goal.** A goal candidate's current `state:` value drives actionability. `active` → high (the user is already oriented toward it; surfacing the bridge to another active goal is a planning move they can take this week). `paused` → medium (revisiting a paused goal alongside an active anchor is exactly the cluster-thinking moment a project membership signal is meant to catalyse). `done` / `abandoned` → zero (closed goals are historical reference, not actionable bridges). The candidate's current `state:` is read from the latest timeline entry (or scalar form when degenerate) per `_timeline.md`.
  - **Recap-affirmed bump.** When the candidate goal appears in the most recent `recaps/recap-<YYYY>-W<WW>.md`'s `goal_movements:` list with a non-empty `delta:` field, the recap confirms the goal is actively moving — keep actionability at its `state:`-driven value (no penalty). When the candidate goal is named in the most recent recap's `# Next week framing` body block, treat actionability as **high** regardless of the goal's `state:` value (including `paused`) — the user explicitly committed it as next-week focus, the strongest available actionability signal short of an in-week state transition. Read the latest recap via `ls <vault>/recaps/recap-*.md | sort | tail -1`; check the structured frontmatter via `head -30`.
- **Note.** Has an open next-action, an unexpired `expires:` in the future, or `expires: never` → medium-to-high depending on how well it dovetails with the anchor. Already-expired with no follow-up → zero.
- **Metric.** Most recent `history:` append within 30 days → high (the number is moving — a recently-changing metric is the most actionable evidence the anchor goal is alive or stuck). 30–90 days → medium. >90 days → low (forgotten-but-tracked — bridging may itself be the prompt to revisit). Only the seed entry, no later appends → low (the user committed to track it but never followed through; surfacing it is itself the bridge).
- **Profile value/skill.** Named in `profile/me.md` `# Values` / `# Skills` and not yet exercised against this anchor → medium. If the value is the very thing the anchor commits to, treat as a stronger candidate.
- **Permission.** A non-confront permission (`mode: nudge` / `observe`) whose domain overlaps the anchor's topic → low-to-medium. Confront permissions are not bridge candidates — confrontation is `confront`'s job.

A bridge is actionable as a **question or invitation**, not necessarily as a chore: "ping Anna this week" qualifies; "consider why X relates" qualifies if the user can plausibly sit with it. Pure observation with no follow-through does not.

### Tests

- Anna, last mention 4 months ago in a note → high.
- Old colleague, last mention 18 months ago → low. Surface only if `concept_overlap` is very high.
- A note about reading lists with `expires: never` and a tag overlapping the goal → medium.
- A profile value (`autonomy`) cited only in onboarding stories, anchor-goal involves a workplace decision → medium.

## recency_gap

How "forgotten" the candidate is, relative to the anchor's working horizon. The point of a bridge is to surface something the user *isn't currently considering* — so an entity that's already in this week's notes adds nothing.

Semantics by candidate type:

- **Person.**
  - 0–7 days since last mention/contact → **zero** (already top-of-mind).
  - 7–30 days → low.
  - 30–90 days → medium.
  - 90–365 days → high (the sweet spot — long enough to be forgotten, recent enough to revive).
  - >365 days → low (likely faded out of life; revive only if `concept_overlap` is high).
- **Note.**
  - Referenced (linked or grep-mentioned) in the last 7 days → zero.
  - 7–30 days → low.
  - 30+ days, still unexpired or `never` → medium-to-high.
- **Goal.** Read the file's last-modified date (`git log -1 --format=%ad --date=short -- <path>`) — that's the freshest signal of the user's attention to this goal.
  - 0–7 days → zero (the user is actively working it; bridge would be repetition).
  - 7–30 days → low.
  - 30–90 days → medium (haven't-thought-about-it-recently zone).
  - 90+ days on a goal still in `state: active` → high (the goal is forgotten-but-open — exactly the gap the project membership signal is meant to surface alongside the anchor).
  - For `state: paused`, recency_gap reads as if active (paused goals can still bridge meaningfully across long gaps). For `state: done`/`abandoned`, actionability is already zero — recency_gap is moot.
  - **Recap-silence gap.** If the candidate is `state: active` and absent from `goal_movements:` in each of the last ≥4 weekly recaps, promote `recency_gap` to **high** regardless of the file-mtime bucket above. List the recaps via `ls <vault>/recaps/recap-*.md | sort | tail -4`; for each, grep the structured `goal_movements:` block (or `head -40`) for the goal-id; promote only if the goal is absent from all four. Recap-silence on an active goal is a stronger forgotten-but-open signal than mtime alone — the user has been recapping other things week after week and this one slipped through, which is exactly the bridge moment. If fewer than 4 recap files exist, skip this signal entirely — the file-mtime cutoffs above remain authoritative.
- **Metric.** Read the date of the most recent `history:` entry — that's the freshest signal, regardless of file `updated:` or grep-mention.
  - 0–7 days → zero (the user is actively logging it; bridge would be repetition).
  - 7–30 days → low.
  - 30–90 days → medium.
  - 90+ days on a metric whose `edges:` cite an `active` linked goal → high (the metric is forgotten-but-tracked — exactly the gap a bridge should surface).
  - No `history:` movement since creation → high if the linked goal is still `active` (commitment to track that quietly lapsed); else low.
- **Profile value/skill.**
  - Cited in any vault entity in the last 30 days → zero (the user is already exercising it).
  - 30–90 days → low-to-medium.
  - 90+ days untouched → high (long-untouched values that bridge to a current goal carry weight).

### Rationale

The `recency_gap` curve is the best-justified-given-no-data shape, tuned to the user's natural review cadences. Bridge wants gap, not freshness — the inverse of [`insight-ranking.md`](insight-ranking.md)'s `recency` factor (same source signal — vault git mtime / grep-mention — opposite direction).

Per-bucket reasoning, Person variant (Note and Profile-value follow the same intuition with type-specific cutoffs):

- **0–7d zero**: candidate is in working memory. Surfacing it as "you forgot X" is theatre — the user almost certainly thought about them this week.
- **7–30d low**: plausibly already considered without the agent's prompt. Surfacing isn't theatre but adds little leverage.
- **30–90d medium**: the "haven't-thought-about-them-recently" zone. Genuine forgotten-but-not-faded territory.
- **90–365d high (sweet spot)**: long enough that the user wouldn't naturally reach for the connection; recent enough that the relationship hasn't faded out of life. This is where the agent's outside view delivers the most leverage — the user can't see it because they're inside their own life.
- **>365d low (not zero)**: the candidate is cold but not dead. Going to zero would lose long-term reconnections; staying at "low" gates them behind exceptional `concept_overlap`.

**Why type-specific cutoffs differ.** A profile value is "exercised" by being cited anywhere; a person is "kept warm" by being mentioned at all; a note is "active" by being linked-from. Each has a different freshness clock — values fade slower than people, who fade slower than notes — so the per-type boundaries reflect those rhythms rather than imposing one curve on all three.

The curve is open to retuning when accumulated vault data permits. If the `bridge` skill's surfacing pattern shows the curve dominating `concept_overlap` or `actionability` too aggressively, tune the buckets rather than reverting.

### Tests

- Anna last mentioned in a note 4 months ago, anchor is an active goal involving sales → 90–365 day window → high.
- Anna mentioned in this morning's brainstorm → zero. Drop, no bridge.
- A note tagged `sales` written today, anchor is the sales goal → zero (already in working memory).
- Profile value `craft` last cited in journal 6 months ago, anchor commits to a craft-heavy project → high.

## rotation_penalty

A multiplier ∈ [0, 1] that down-weights candidates the agent has recently surfaced as a bridge (or cited via any other skill). Independent from `recency_gap`: a candidate can be cold in the user's life *and* fresh in the agent's mouth at the same time.

Read each `(anchor, candidate)` pair's relevant `last_surfaced:` frontmatter (per `PERSONAOS.md §5 #9` — agent bookkeeping, written automatically when a skill cites the entity). Use the **lower** penalty across the anchor and the candidate. The shared third entities (one-hop wiki-links contributing to `concept_overlap`) do not factor in — only the two principals being bridged.

### Curve

`penalty = 1 − exp(−Δ / 3)` where Δ is days since `last_surfaced:`, clamped to [0, 1]. Identical curve to [`insight-ranking.md`](insight-ranking.md):

| Days since `last_surfaced:` | Penalty |
|---|---|
| 0 (today) | **0** (drop) |
| 1 | 0.28 |
| 3 | 0.63 |
| 7 | 0.90 |
| ≥ 14 | ≈ 1.0 |
| unset | **1.0** |

The 3-day half-life is shared with `insight-ranking.md` so that the same entity can't be bumped by both rankers in the same window.

### Rationale

- The `recency_gap` axis already pushes the agent toward forgotten candidates. But forgotten-by-the-user is not the same as forgotten-by-the-agent: the agent might have surfaced the same forgotten person yesterday as a bridge, and the user reads "again?" not "good catch".
- Using the lower of `(anchor, candidate)` is conservative: if either side was just quoted, the bridge feels like restating a recent thread rather than opening a new one.
- The same 3-day half-life as `insight-ranking.md` is intentional. Bridges and insights compete for the same "agent has something to say" airtime; if their rotation curves were misaligned, the user would see suspicious clustering of repetitions in one channel while the other looked fresh.

### Tests

- Anna last surfaced as a bridge target yesterday → `penalty ≈ 0.28` → bridge re-proposing Anna scores low even if `recency_gap` is high.
- Goal-startup never surfaced (no `last_surfaced:` on the anchor or candidate) → `penalty = 1.0` → unaffected.
- Anchor `goal-startup` surfaced 5 days ago by `insight`, candidate `note-2025-q3-strategy` surfaced 0 days ago by `chat ANSWER` → `penalty = min(0.81, 0) = 0` → drop.

### Counter-examples

- ❌ Including the shared third entities (one-hop links) in the penalty — those signal `concept_overlap`, not what's on the agent's lips. They contribute structurally; they don't count for rotation.
- ❌ Resetting the penalty when the user explicitly asks for "more bridges" — consumer-side override, not formula change. The algorithm stays deterministic.

## Composition and floor

All four axes must clear a non-zero bar. The floor is qualitative — the agent is the scorer, in reasoning, before showing anything to the user. There is no numerical threshold to compute.

**No-padding rule.** If no candidate clears the floor on all four axes, the consumer **says so explicitly** rather than picks the best of a bad lot. Same rule as `insight-ranking.md` and `confrontation-threshold.md`. A bridge skill that produces nothing today is doing its job; one that fabricates a bridge to feel useful is the failure mode.

## Calibration

The number of (anchor, candidate) survivors above the floor depends on how much the vault has accumulated and how many active goals exist. A reasonable consumer-side rule: **at most 3 bridges total per run, ranked descending by score, across all anchors**. If multiple anchors produce equally strong bridges, prefer diversity (don't surface three bridges all anchored on the same goal — pick the strongest per anchor first, then fill).

Within a single anchor, the same candidate can only appear once per run. Across runs, a `time-since-last-mention`-style decay is **not** applied at the algorithm level — the consumer can implement a same-bridge-collision check on its own (e.g. drop a bridge already proposed in the last 14 days unless `recency_gap` has materially shifted), but the formula itself is stateless.

## Out of scope

These look adjacent but are **not** governed by this algorithm:

- `surprise × actionability × recency` — see [`insight-ranking.md`](insight-ranking.md). `insight` notices things the user couldn't see; `bridge` connects things the user *could* see but didn't link. Adjacent magic moments, different formulas.
- `gap × recency × time-since-last-mention` — see [`confrontation-threshold.md`](confrontation-threshold.md). Confrontation names a stated-vs-actual contradiction under explicit consent. Bridge surfaces a missing connection without judgement; no permission gate.
- `importance × feasibility` — used by `brainstorm` to rank next-action candidates. Planning, not bridging.
- LLM-fuzzy concept matching (body-text keyword overlap, embeddings) — deferred until tag + one-hop signals prove insufficient. Adding it would change the determinism profile of bridge entirely.
- **Recap as bridge candidate or anchor.** Recaps are *signal sources* for the actionability and recency_gap axes (the recap-affirmed bump and recap-silence gap above) — they are not themselves bridged. A recap pair never appears as `(anchor, candidate)`; the latest recap's frontmatter is read as evidence on a goal anchor's score. Same shape as the current deferral on project-as-candidate.
