# Tone — `tone:` on event / recap

This file documents the `tone:` frontmatter field shared by the two snapshot entity types: `event` and `recap`. It is the **structured channel** for "the user's emotional state during this episode (or this week)."

`tone:` is the structured complement to:

- Body prose — the verbatim phrasing of how the moment felt, the human-readable narrative.
- Topic / tag slugs — what the moment was *about*, not how it *felt*.

Where prose is for *humans*, `tone:` is for *grep* and the rankers — one short slug answering one structural question, surfaceable in `insight-ranking` cross-context patterns without re-parsing body text.

## When applicable

`tone:` is supported on two entity types:

- **`event`** — the user's tag for emotional state during the episode. One snapshot per file.
- **`recap`** — the user's tag for the week as a whole. One snapshot per ISO week.

It is **optional** on both. Absence means "no charge marker in the originating utterance, and the user did not volunteer one." That is the common case — most events and most recaps will not carry `tone:`.

`tone:` is **not** a timeline-typed field. Both `event` and `recap` are immutable snapshots: an event happened with the tone the user named at the time; a recap captured a week's tone. Plain string is correct. No append-on-change shape — if the user later reframes the same moment differently, that's a new event or a new recap, not a mutation of the old one.

`tone:` does not appear on `note`, `goal`, `question`, `project`, `person`, `metric`, `permission`, or `profile`. Those entities are either continuous (state-driven, timeline-typed) or aspect-of-self rather than aspect-of-moment. The two snapshot types are the only ones where a user's emotional state has a single, well-defined slot.

## The shape

`tone:` is a single short slug — one word or hyphenated short phrase. Same shape as `kind:` on `event`.

```yaml
---
id: event-2026-04-30-anna-conference
type: event
happened: 2026-04-30
kind: conversation
participants: [person-anna-k]
topics: [conference, funding]
tone: stuck
---
```

Or, equivalently:

```yaml
tone: in-flow
```

The value is a slug — lowercase, no spaces, hyphens for multi-word values. Same casing convention as `tags:` and `topics:`.

## Canonical vocabulary

The agent proposes from this set when an utterance carries an emotional-charge marker:

| Slug | Meaning |
|---|---|
| `overwhelmed` | Too much input, too little capacity. Drowning. |
| `motivated` | Energy oriented at a clear next step. Pulled forward. |
| `stuck` | Capacity present but no traction. Spinning. |
| `in-flow` | Engaged, productive, time disappears. The good kind of fast. |
| `anxious` | Capacity blocked by worry, not workload. Wired. |
| `satisfied` | Completed, settled, post-effort calm. Done. |

Ad-hoc values are allowed — schemas are hints (per [PERSONAOS.md §3](../../PERSONAOS.md)), not strict validation. The agent proposes from the canonical list; the user can override with any single-word slug (`drained`, `wrecked`, `lit`, `flat`, etc.). The user's word lands verbatim.

## Propose-then-confirm convention — user-tagged only

`tone:` is **user-tagged only**. The agent never writes the field without explicit user confirmation. Auto-sentiment is rejected — the agent does not decide the user's mood, and any drift toward inferred-from-utterance tone would re-introduce the LLM-sycophancy failure mode that PersonaOS's permission layer (`PERSONAOS.md` §10) is designed to escape.

The propose-then-confirm flow lives in [`../skills/chat/SKILL.md`](../skills/chat/SKILL.md) at REMEMBER step 1b and applies to `event` REMEMBER only. Brief shape:

1. The `chat` skill is about to write an `event-*.md` and the user's utterance carries an emotional-charge marker (Russian: «напрягает / выгораю / застрял / устал / на подъёме / лечу / вязну / на нервах / не вывожу / отпустило». English: "exhausted / burned out / stuck / wired / in the zone / overwhelmed / anxious / drained / wrecked / settled").
2. The skill proposes one tag from the canonical list matching the marker's polarity. Single line: «звучит как `stuck` — отметить?» / "sounds like `stuck` — tag it?".
3. **Confirmation** → write `tone: <proposed-value>`.
4. **Override** → write the user's word verbatim as `tone:`.
5. **Decline / non-engagement** → omit `tone:` entirely; write the entity ambient.

Without an emotional-charge marker in the utterance, the skill does not propose. This is a LOOKUP-stage clarification, not RECONCILE — there is no conflict, only an offer to tag.

**Recap-side tone proposal is deferred.** `recap` creation flows through the `/recap` skill, not through `chat`. At this card the `recap` skill does not propose a week-level tone; users can set `tone:` on a recap manually in any markdown editor, or the field stays absent. A follow-up card can extend `recap` with a parallel propose-then-confirm flow on the user's framing utterance.

## LOOKUP recipes

- **All tone-tagged snapshots** — `git -C <vault> grep '^tone: ' events/ recaps/`. Lists every event / recap that carries a tone tag with its value.
- **Filter by tag** — `git -C <vault> grep -l '^tone: stuck$' events/`. Lists every event tagged `stuck` (or any other slug). Use when the user asks "когда я последний раз был в потоке?" / "what was I anxious about last month?".
- **Per-participant tone histogram** — `git -C <vault> grep -l 'person-anna-k' events/ | xargs grep -h '^tone: ' | sort | uniq -c | sort -nr`. Counts tone slugs across every event involving a given participant. Use to detect cross-context tone polarity (e.g. "every meeting with [[person-anna]] is `stuck`" — the per-person pattern that no single event exposes).
- **Per-goal tone over time** — `git -C <vault> grep -l 'goal-startup' events/ | xargs grep -h '^happened\|^tone:' | paste - -`. Pairs `happened:` with `tone:` per file, to read the trajectory chronologically. Use to detect tone shifts on a previously-flat goal.
- **Frontmatter peek** — `head -20 <vault>/events/<id>.md` shows `tone:` inline alongside other frontmatter without parsing the whole file.

## Rankers read this

`insight-ranking` reads tone-shift patterns as **Surprise** signals — see [`../algorithms/insight-ranking.md`](../algorithms/insight-ranking.md) for the canonical examples. The two patterns it surfaces:

- **Cross-context tone reversal** — per-participant or per-domain polarity that no single event exposes. Read with the per-participant histogram recipe above.
- **Tone shift on a previously-flat goal** — events shift from one tag to another over a window without the goal's `state:` or any linked `metric.history:` moving. The mood is the only signal that's moved.

`bridge-relevance` does not currently read `tone:`. If tone-shift patterns become a strong cross-goal bridging signal in practice, that's a follow-up card.

## Schemas are hints

Per [PERSONAOS.md §3](../../PERSONAOS.md), schemas are guidance, not strict validation. The `event.json` and `recap.json` schemas describe `tone:` as `type: string` and list canonical values in the description; the "user-tagged only, propose-then-confirm" rule is documented per-schema and policed by the `chat` skill flow, not by JSON-schema-level conditional validation. The coherence linter does not validate `tone:` against the canonical vocabulary — open string is the design.
