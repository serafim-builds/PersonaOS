# Algorithm: Insight ranking

The rule for picking which observation, out of any candidate set, the agent surfaces to the user as a "noticing". Used wherever the agent has a choice of more than one thing to point out and has to decide which (if any) is worth the user's attention.

**Current callers:** `brainstorm` skill (cross-domain insight block), `onboard` skill (cross-story insight in §5c). Future callers will reuse this same rule — the formula is consumer-agnostic.

## Formula

```
score = surprise × actionability × recency × rotation_penalty
```

Multiplicative, not additive. A zero on any axis drops the candidate, regardless of how strong the others are. This is deliberate: the failure modes on each axis are different products entirely.

- High surprise, zero actionability → trivia. Interesting, useless.
- High actionability, zero surprise → chore reminder. Useful, dull.
- High surprise + actionability, stale recency → archaeology. The pattern is real but the user is no longer in it.
- High on the first three but the agent just quoted these entities two turns ago → repetition. Not magic, noise.
- All four → the magic moment. Rare on purpose.

Note that `recency` and `rotation_penalty` encode different signals: `recency` is **user freshness** (is this still in the user's life?), `rotation_penalty` is **agent memory** (did I just say this?). Same source field — vault state — different uses. Don't conflate.

## Surprise

An observation is **surprising** iff it is **not derivable** from material the user has already produced or stated — their profile, their recent journal, the prompt the agent just asked, what the user said in this very session.

### Tests

- Would the user, on reading this, say _"I knew that"_ → not surprising.
- Does it collapse a non-obvious link between ≥2 entities, facets, or domains → surprising.
- Could a stranger have written this from the same data → surprising. Could only the user have written this → derivable.

### Counter-examples

- ❌ "User mentions work often." Derivable from word-frequency.
- ❌ "You talk a lot about freedom." Same — surface frequency, not connection.
- ❌ Anything that's about a recurring **person**, not a user **pattern** ("Anna keeps showing up"). Person co-occurrence belongs in the person file, not in an insight.
- ❌ Echoing a pattern the user named themselves in their own words this session. The **no-echo rule**: the user said it; the agent rediscovering it as if novel is theatre. Either elevate it with citations across multiple sources, or pick a different observation.
- ✅ "Anna shows up in three stuck contexts in a row." Cross-context pattern, not derivable from any single entity.
- ✅ "In pride you described moving toward people, in regret away from them — same person both times." Cross-facet contradiction.
- ✅ "Salary up 30% since November but [[goal-savings-target]]'s `# Notes` haven't moved — gain isn't being captured anywhere downstream." Two-entity pattern: a metric reversing or accelerating between consecutive `history:` entries that the linked goal hasn't absorbed. Not derivable from either entity alone.
- ✅ "[[metric-gym-sessions-per-week]] hasn't moved in 90 days, [[goal-physical-routine]] is still `state: active`." A flat metric on an active goal it `relates_to:`s — the silence itself is the noticing. The user can't see this from either file in isolation.
- ✅ "Cross-recap direction reversal." A metric whose `delta` is positive in `recap-<YYYY>-W<WW>` and negative in `recap-<YYYY>-W<WW+1>`. Detected by reading two adjacent recaps' `metrics:` arrays and comparing `delta` signs. Not derivable from any single entity — the metric file shows the trend, the recap pair shows the framing context. Surface only when the reversal isn't already named in either recap's body.
- ✅ "Goal explicitly named in `# Next week framing` of `recap-<YYYY>-W<WW>`, no `goal_movements:` row in `recap-<YYYY>-W<WW+1>`." User committed forward, the next week passed without observable activity. The silence-on-a-named-commitment shape that `confront` would punish under permission — but in soft form, that's an `insight` candidate. Read `head -40` of two adjacent recaps; if the prior `# Next week framing` names a goal-id and the subsequent `goal_movements:` does not, the gap is the noticing.
- ✅ "Cross-context tone reversal." Most `[[event-…]]` with `[[person-anna]]` carry `tone: stuck`; events with `[[person-bob]]` carry `tone: in-flow`. Per-participant tone polarity that no single event exposes — only visible across the set. Read with `git -C <vault> grep -l 'person-anna-k' events/ | xargs grep -h '^tone: ' | sort | uniq -c | sort -nr` per participant. See [`../schemas/_tone.md`](../schemas/_tone.md) for the user-tagged-only convention; the agent reads what the user has tagged, never auto-derives mood.
- ✅ "Tone shift on a previously-flat goal." Events linked to `[[goal-startup]]` shift from `tone: stuck` (last 60 days) to `tone: motivated` (last 14 days) without the goal's `state:` or any `[[metric-*]]` `history:` moving. The mood is the only signal that's moved — worth surfacing because the user themselves may not yet have noticed the shift. Pair the per-goal event walk (`git -C <vault> grep -l 'goal-startup' events/`) with the chronological tone read (`grep -h '^happened\|^tone:' | paste - -`).

## Actionability

An observation is **actionable** iff a concrete next step or reframe can plausibly follow from it within the user's near-term horizon — a week-scale decision, a person to talk to, a small experiment, an inquiry to sit with.

"Actionable as a question" counts. A soft-question form ("worth thinking about why?") that prompts the user to look closer is a valid action. Pure observation with no follow-through is not.

### Tests

- Does it suggest a specific next thing — a person, a decision, a frame, an experiment → actionable.
- Is it pure observation with no follow-through → not actionable.
- Does it require longitudinal data the vault doesn't have yet (e.g. quarter- or year-over-year deltas in a one-week-old vault) → not actionable in this run.
- Does its delivery require an **active** `permission-confront-<domain>` (per `PERSONAOS.md` §10) for the topic, and the user has not granted one → not actionable in confrontation form. Soften to a question or drop.

### Counter-examples

- ❌ "You talk a lot about freedom." No follow-through.
- ❌ "You said health was #1 but logged zero gym time. Explain." Confrontation phrasing on the `health` domain. Allowed only with an active `permission-confront-health` (`PERSONAOS.md` §10). Without one, the agent stays soft — drop, or re-phrase as a curious noticing.
- ✅ "Three of the last four wins involved [[person-…]]. Worth thinking about why?" Implies an inquiry; the user can sit with it or not.
- ✅ "You named X as a priority three weeks ago and haven't mentioned it since. Is it still alive?" Implies a decision: revive, kill, or re-scope.

## Recency

An observation's **recency** is the freshness of the **youngest signal** in the underlying pattern — the most recent vault touch (git mtime or grep-mention) of any entity cited in the observation. Brand-new mentions get full weight; long-dormant patterns decay.

The agent picks the cheapest lookup mechanism for the situation; the spec does not prescribe the source signal (matching the convention in [`bridge-relevance.md`](bridge-relevance.md)).

### Curve

Insight wants freshness. The curve peaks at 0–7 days since the youngest contributing signal and decays:

- 0–7 days → **high**. Pattern is alive in the current week's life. Weekly journal/brainstorm cadence — the user is "in" it.
- 7–30 days → **medium-high**. Still actionable; monthly review window.
- 30–90 days → **medium**. Receding. The pattern is real but no longer current.
- 90–365 days → **low**. Archaeological. Surface only if `surprise` is exceptional.
- >365 days → **zero** (drop). Cross-year deltas belong to the future Compounding Engine, not insight.

### Rationale

The cutoffs are tied to the user's natural review cadences:

- **7d cutoff**: weekly journal / `brainstorm` rhythm. Within a week the pattern is current life.
- **30d cutoff**: monthly journal-review window. Standard "still recent" horizon.
- **90d cutoff**: quarterly horizon — matches [`confrontation-threshold.md`](confrontation-threshold.md) and the future Quarterly Review skill.
- **365d floor**: same year. Beyond this, an observation is about who the user *was*, not who they *are* — and a future Yearly Mirror / Compounding Engine are the right consumers, not `insight`.

The curve is the best-justified-given-no-data shape, intentionally tuned for vaults with weeks-to-months of history. Open to retuning when accumulated vault data permits.

### Tests

- Observation supported by a journal note from yesterday and a profile fact from a year ago → **high**. The youngest signal (yesterday) wins.
- Observation supported only by onboarding-story notes 14 months old → **zero**. Drop. Defer to a future Compounding Engine pass.
- Observation supported by a person-file last touched 6 weeks ago → **medium-high**.
- Observation about something the user "haven't mentioned in three weeks" — the *not-mentioning* signals actionability, but the youngest contributing signal (the priority-naming three weeks ago) sits in the medium-high window. Survives.
- Observation supported by the latest `recaps/recap-<YYYY>-W<WW>.md` (≤ 7 days old by `created:` field, or by being the latest entry in `ls recaps/recap-*.md | sort | tail -1`) → recency = **high**. Recaps are weekly snapshots; the latest one is by definition in the current cadence window, so an observation grounded in this week's recap is current life regardless of how old the underlying entities are.

### Counter-examples

- ❌ "Across pride, regret, and deferred you all named avoiding direct conflict" — supported only by onboarding-story notes 18 months old. Surprise high, actionability high, but **recency zero** — the user is no longer in that pattern. Drop, or defer to Compounding Engine.
- ✅ "Three of the last four wins involved [[person-anna]]." Wins are journal entries from this week. Recency = high.
- ❌ "Two years ago you said freedom was your top value, and yesterday you said it again." Surprise zero (echo), but even if it weren't — recency would still pull this toward zero on the older side and high on the newer side; the youngest-signal rule keeps this borderline survivable, but the surprise floor drops it first.

## Rotation penalty

A multiplier ∈ [0, 1] that down-weights candidates whose cited entities the agent has recently surfaced. Independent from `recency`: a pattern can be both fresh in the user's life and stale-from-the-agent's-mouth at the same time, and the latter is what this axis catches.

Read each entity's `last_surfaced:` frontmatter (per `PERSONAOS.md §5 #9` — agent bookkeeping, written automatically when a skill cites the entity). For the candidate observation, the rotation penalty is the **lowest** value across cited entities — one entity quoted yesterday poisons the whole observation, since the user will hear "you mentioned this just now" no matter which entity in the observation triggers that pattern.

### Curve

`penalty = 1 − exp(−Δ / 3)` where Δ is days since `last_surfaced:`, clamped to [0, 1]. Practical points:

| Days since `last_surfaced:` | Penalty |
|---|---|
| 0 (today) | **0** (drop) |
| 1 | 0.28 |
| 2 | 0.49 |
| 3 | 0.63 |
| 7 | 0.90 |
| ≥ 14 | ≈ 1.0 |
| unset (never surfaced) | **1.0** |

The 3-day half-life is the best-justified-given-no-data shape — fast enough that an entity skipped today is competitive again within a week, slow enough that two adjacent skill runs don't repeat the same citations. Open to retuning when accumulated vault data permits.

### Rationale

- Today's `recency` axis encodes user freshness via git mtime. A pattern can be hot in the user's life *and* just-said by the agent — both apply. The rotation penalty catches the second case independently.
- The "lowest across cited entities" rule is conservative on purpose: if the observation's surface-line names a person the user heard about two minutes ago, the user reads it as repetition regardless of how fresh the *other* cited entities are.
- A `last_surfaced:` of "today" → zero (drop) matches the zero-on-any-axis floor of the wider formula. The agent should never re-cite within a single conversational turn or within minutes; that's mechanical repetition, not insight.
- The penalty is forgiving past the 7-day mark — past a week, repetition stops feeling like a loop and starts feeling like callback. By 14 days it's effectively gone.

### Tests

- Entity X surfaced today (`last_surfaced: <today>`) → `penalty = 0` → drop the whole observation citing X, regardless of other axes.
- Entity X surfaced 4 days ago → `penalty ≈ 0.74` → still in the running, but a competing observation citing fresh-mouth entities outscores it.
- Entity X has no `last_surfaced:` field (never cited, or pre-rotation-feature vault) → `penalty = 1.0` → unaffected.
- Observation cites three entities, two surfaced 8 days ago and one surfaced today → `penalty = min(0.93, 0.93, 0) = 0` → drop.

### Counter-examples

- ❌ Soft-averaging the penalty across cited entities (`penalty = mean(...)` instead of `min(...)`) — defeats the conservative rule. One stale repeat in the surface-line still reads as repetition; the average smooths it away.
- ❌ Dropping the penalty when the user explicitly asked to "tell me again" — that's a consumer-side override (the skill can choose to bypass), not a formula change. The algorithm stays deterministic.
- ❌ Combining with `recency` into one axis — they encode different signals and trip on different inputs. Keep them separate; both multiply.

## Composition and floor

All four axes must clear a non-zero bar; one strong axis cannot rescue a zero on another. The floor is qualitative — the agent is the scorer, in reasoning, before showing anything to the user — not a numerical threshold.

**No-padding rule.** If no candidate clears the floor on all four axes, the consumer **says so explicitly** rather than picks the best of a bad lot. This is the same rule already enforced by skill invariants ("Don't fabricate to fill blocks", `insight = none` escape hatch). A short honest output beats a padded one.

## Calibration

The cardinality of the candidate pool does not change the formula:

- 1 candidate (today's `brainstorm`, today's `onboard`): apply the formula as a yes/no gate. Either the candidate clears all four axes or the consumer outputs "none this round".
- N candidates (future batch insight engine): rank by score, present the top 1–3 survivors above the floor, drop the rest.

The consumer decides what "present" means (a question in chat, a soft-question note in the vault, a quarterly review entry). The formula only decides what survives.

## Out of scope

These look adjacent but are **not** governed by this algorithm:

- `importance × feasibility` — used by `brainstorm` to rank the five **next-action** candidates. Different axes, different purpose (planning, not noticing). When a second consumer needs it, extract it into its own algorithm spec.
- `gap × recency × time-since-last-mention` — see [`confrontation-threshold.md`](confrontation-threshold.md). Used by the `confront` skill for stated-vs-actual gaps. Gated by `PERSONAOS.md` §10 permissions. Not this rule.
- **Three uses of recency, one source signal.** This file's `recency` factor is the **freshness** of the supporting signal — `insight` wants the pattern to be current. [`bridge-relevance.md`](bridge-relevance.md)'s `recency_gap` is the inverse — `bridge` wants the candidate to be forgotten. [`confrontation-threshold.md`](confrontation-threshold.md) uses both `recency` (of the gap event) and `time-since-last-mention` as gating terms. Same source signal — vault git mtime / grep-mention — three different uses. Don't conflate them.
