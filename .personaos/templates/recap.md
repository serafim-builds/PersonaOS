---
id: recap-<YYYY>-W<WW>
type: recap
week: <YYYY>-W<WW>
created: <YYYY-MM-DD>
focus: <one line — pulled from prior recap's # Next week framing, or asked of the user on first recap>
actual: <one line — what the week actually became>
goal_movements:
  - {goal: goal-<slug>, delta: <free-form one-liner>}
  # - {goal: goal-<slug>, delta: <...>, from_state: active, to_state: paused}
metrics:
  - {metric: metric-<slug>, current: <number>, prior: <number>, delta: <signed number>}
links: [<every entity cited in body or in goal_movements/metrics — flat list of ids>]
# tone: <overwhelmed | motivated | stuck | in-flow | anxious | satisfied — only when the user names it; see _tone.md>
source: inferred
derived_from: [<every entity walked during synthesis — active goals, in-week events, in-week metric movements, prior recap>]
---

<!--
Recaps are immutable weekly snapshots. Filename embeds the ISO week (recap-<YYYY>-W<WW>.md);
same-week re-runs default to a versioned filename (recap-<YYYY>-W<WW>-2.md) — the original
stays frozen. No expires:, no state: — recaps don't age out and don't transition. The
future triage skill does not touch recaps.

ISO-week semantics: derive both YYYY and WW from isocalendar() — at year boundaries the
ISO year may differ from the calendar year (2026-W01 may include Mon 2025-12-29). Use the
3-tuple (iso_year, iso_week, iso_weekday) and never naïve calendar-week arithmetic.

source: inferred is mandatory — recaps are agent-aggregated by definition, and
derived_from: must be non-empty (per _provenance.md). The agent never invents focus: from
scratch — pull from the prior recap's # Next week framing block, or ask the user on the
first recap. The honest case when the prior framing was skipped is "(no framing set last
week)", not invented prose.
-->


# Week

ISO week <YYYY>-W<WW>: <Mon-date> to <Sun-date>.

# Focus (intended)

<one line — what the user (or, on first recap, the user via question) committed to coming into the week>

# Actual

<one line — what the week actually became, derived from in-week events / state changes / metric movement>

# Goal movements

- [[goal-<id>]] — <delta one-liner>. <(state-change parenthetical if any: was active, now paused)>
- <one bullet per row in `goal_movements:` — drop goals that didn't move>

# Metric movements

- [[metric-<id>]]: prior <P> → current <C> (delta <signed N>).
- <one bullet per row in `metrics:` — drop metrics that didn't move>

# Highlights

- <2–4 bullets: notable events, decisions, surprises from the week. Each cites at least one [[wiki-link]].>

# Next week framing

<one paragraph or 2–3 bullets — what the user (with the agent's nudge) wants to anchor next week's focus on. This block becomes next recap's `focus:` source verbatim, so write it as a forward-claim the user can stand behind.>
