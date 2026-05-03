---
id: goal-<slug>
type: goal
name: <display name>
state: active
created: <YYYY-MM-DD>
due: <YYYY-MM-DD or never>
tags: []
links: []
---

<!--
`state:` is timeline-typed (see `.personaos/schemas/_timeline.md`). New goals seed the scalar
form; the chat skill upgrades to the array form on the first transition (active → paused, etc.)
and appends every subsequent transition as a new `{from, value}` entry.
-->


# Why

<One or two sentences on the motivation behind this goal — the underlying need, deadline, or commitment.>

# Definition of done

<What does success look like, concretely? A binary checkable outcome is best; if the goal is open-ended, name the signal you'll use to declare it done.>

# Notes / progress

<Free-form running log. Each substantive update is its own commit (`update goal-<slug>: <field>`); when the goal closes, transition `state` to `done`/`abandoned` (upgrading the scalar to a timeline array per `_timeline.md` if this is the first transition) and add `closed_at:` in the same commit.>
