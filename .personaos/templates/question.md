---
id: question-<slug>
type: question
name: <the dilemma framed as a question>
state: open
opened: <YYYY-MM-DD>
options:
  - <option 1>
  - <option 2>
tags: []
links: []
---

<!--
`state:` is timeline-typed (see `.personaos/schemas/_timeline.md`). New questions seed the
scalar form (`open`); the chat skill upgrades to the array form on the first transition
(open → resolved / abandoned) and writes `resolved_at:` plus `resolution:` in the same
commit. Resolution is a CONNECT (timeline append), never a RECONCILE.
-->


# The dilemma

<One or two sentences framing the strategic choice. What's the tension? Why is it sitting unresolved?>

# Options

<One bullet per option. Pros and cons or rationale for keeping the option on the table. Free-form — these are the user's own framings, not a decision matrix.>

# Holding pattern

<Optional. What the user is doing (or not doing) while this stays open — interim moves, decisions parked, projects on hold pending resolution. Mirror anything in the `holding_pattern:` frontmatter array here so a reader gets context.>

# Notes / thinking

<Free-form running log. New evidence, conversations that nudged the thinking, dates the question almost resolved. When the question resolves, transition `state` to `resolved` (or `abandoned`) — upgrading the scalar to a timeline array per `_timeline.md` if this is the first transition — and write `resolved_at:` plus `resolution:` in the same commit.>
