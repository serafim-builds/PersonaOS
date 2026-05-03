---
id: goal-api-rewrite
type: goal
name: Modernise the public API layer
state: active
created: 2026-04-30
due: 2026-12-31
tags: [backend, infrastructure]
links: [profile-me]
edges:
  - blocked_by: goal-hire-junior-backend
---

# Why

The current API was bolted on three years ago and is the bottleneck on every customer-facing improvement. Rewriting it unblocks the next platform generation.

# Definition of done

The new API serves the top-five customer endpoints with full feature parity, the old endpoints are deprecated with a 6-month sunset notice, and the rewrite is documented end-to-end.

# Notes

Demo file shipped with the PersonaOS examples to illustrate a goal that participates in a multi-goal cluster — see [[project-platform-rework]] for the project that bundles this with [[goal-hire-junior-backend]].
