---
id: question-raise-or-exit
type: question
name: Push for a raise at the current company, or exit for a new role?
state: open
opened: 2026-04-15
options:
  - push for a raise at the current company
  - exit for a new role
  - stay course quietly and re-evaluate in autumn
tags: [career]
links: [profile-me, metric-salary]
---

<!--
Demo file shipped with the PersonaOS examples to illustrate the `question` entity.
A strategic dilemma that hasn't yet collapsed into a goal — once the user picks a
path, state: open upgrades to a timeline-typed array with a resolved entry,
resolved_at: and resolution: land in the same commit, and the goal file that
follows may carry edges: [{relates_to: question-raise-or-exit}] back to here. The
inverse direction stays in prose / links: until the goal exists — typed edges to
non-existent ids fail the dangling-link check by design.
-->


# The dilemma

The current role is comfortable and the salary trajectory is stable, but the climbing rate is slower than the market for someone with this experience. A higher number is plausible either by negotiating up at the current company or by changing companies — neither path is risk-free, and "stay course" is also a real option if the rest of life is good enough.

# Options

- **Push for a raise at the current company.** Lower-risk, preserves context and goodwill. The salary metric shows movement after the spring review (`metric-salary` history: 2500 → 3000), so the company isn't unwilling — but the current trajectory still trails the target.
- **Exit for a new role.** Bigger one-step jump in compensation is plausible. Carries the cost of a fresh ramp and re-establishing trust.
- **Stay course quietly and re-evaluate in autumn.** Default if neither push lands. Buys signal — autumn review + Q3 hiring search results.

# Holding pattern

- The Q3 hiring goal (`goal-hire-junior-backend`) doesn't depend on the answer, but a successful hire materially changes the leverage available for a raise conversation.

# Notes / thinking

Demo file. A real entry would carry a running log of conversations and signals that nudged thinking — comp benchmarks heard from peers, recruiter outreach, a manager's offhand remark. When the question resolves, `state` upgrades to a timeline array (per [`.personaos/schemas/_timeline.md`](../../../.personaos/schemas/_timeline.md)) and `resolved_at:` + `resolution:` land in the same commit.
