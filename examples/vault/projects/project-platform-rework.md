---
id: project-platform-rework
type: project
name: Platform rework (2026 roadmap)
state: active
members: [goal-hire-junior-backend, goal-api-rewrite]
created: 2026-04-30
deadline: 2026-12-31
tags: [backend, infrastructure]
links: [profile-me]
---

# Overview

Bundles the two backend initiatives that have to land together for the next-generation platform — hiring a junior backend engineer to free up bandwidth, and rewriting the public API layer that depends on that bandwidth being freed.

# Goals

- [[goal-hire-junior-backend]] — Frees engineering bandwidth so the rewrite can start without blocking maintenance work.
- [[goal-api-rewrite]] — The actual rewrite; unblocked once the hire lands.

# Notes

Demo file shipped with the PersonaOS examples to illustrate the `project` entity. A real entry would carry a running log of cluster-level milestones, blockers, and dependency notes. When the project closes, transition `state` to `done` or `abandoned` and add `closed_at:` in the same commit.
