---
id: metric-salary
type: metric
name: Monthly salary
aliases: [salary, зарплата, доход, income]
unit: USD
current: 3000
target: 5000
history:
  - date: 2025-11-01
    value: 2500
  - date: 2026-04-15
    value: 3000
    note: After the spring review
tags: [career]
links: [profile-me, question-raise-or-exit]
---

# Why we track this

Demo file shipped with the PersonaOS examples to illustrate the `metric` entity. The number lives here as an append-only series instead of as prose inside a goal body — `git log -- metrics/metric-salary.md` walks the recorded points, and `current:` stays grep-able for ranker skills like `bridge` and `insight`.

The accompanying `[[question-raise-or-exit]]` is the open dilemma about whether the next raise comes from staying or moving. Once that question collapses into a goal, the goal file may carry `edges: [{relates_to: metric-salary}]`. Until then the metric stands on its own — typed edges to entities that don't yet exist trip the dangling-link check (`error` severity by default; see `.personaos/skills/lint/SKILL.md`), so a precursor relationship lives in `links:` and prose, not in `edges:`.

# Notes

Each new data point is one commit (`update metric-salary: history`). When the agent appends an entry whose `date` is today, it rewrites `current:` in the same commit. Corrections to past entries are manual file edits — the chat skill never rewrites or deletes past `history:` entries.
