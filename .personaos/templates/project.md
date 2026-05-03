---
id: project-<slug>
type: project
name: <display name>
state: active
members: []
created: <YYYY-MM-DD>
deadline: <YYYY-MM-DD or never>
tags: []
links: []
---

<!--
`state:` is timeline-typed (see `.personaos/schemas/_timeline.md`). New projects seed the scalar
form; the chat skill upgrades to the array form on the first transition (active → paused, etc.)
and appends every subsequent transition as a new `{from, value}` entry.

`members:` is a flat list of `goal-*` ids. Membership growth is CONNECT (append + commit
`update project-<slug>: members`), never RECONCILE. The inverse — "which project does this
goal belong to" — is grep-computable: `git grep -l 'members:.*goal-X' projects/`. Goals do
not carry a back-pointer; the project file is the single source of truth for membership.
-->


# Overview

<One or two sentences on what this project bundles — the shared theme, deadline, or strategic intent that ties the member goals together.>

# Goals

<One bullet per goal id listed in `members:`. Brief description of each goal's role in the project.>

# Notes / progress

<Free-form running log. Each substantive update is its own commit (`update project-<slug>: <field>`); when the project closes, transition `state` to `done`/`abandoned` (upgrading the scalar to a timeline array per `_timeline.md` if this is the first transition) and add `closed_at:` in the same commit.>
