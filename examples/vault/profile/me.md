---
id: profile-me
type: profile
name: Alex Demo
locations:
  - from: 2018-09-01
    value: Berlin
  - from: 2024-03-01
    value: Tbilisi
tags: [backend, climbing]
links: [note-2026-04-29-story-pride, note-2026-04-29-story-deferred, note-2026-04-29-onboarding-insight, value-autonomy, value-craft, value-candor]
created: 2026-04-29
updated: 2026-04-29
---

# About

Backend engineer, occasional traveler, slowly figuring out what to do next.

# Identity

- Software engineer (backend)
- Climber (indoor + occasional outdoor)
- Long-time journaler

# Interests

- Distributed systems
- Climbing
- Cooking
- Long walks

<!--
Stated principles live as typed entities under `values/`:
[[value-autonomy]], [[value-craft]], [[value-candor]]. The body's `# Statement`
section in each carries the verbatim quote and citation chain. The `confront`
skill iterates that directory rather than parsing a profile section
(see `.personaos/schemas/value.json`).
-->

# Biases

- **Tends to frame departures as principled when they're also tactical.** _"It wasn't about the money, but the offer made it easier."_ ([[note-2026-04-29-story-pride]])

# Skills

- **Decides fast once the cost of waiting becomes clear.** _"By Friday I'd written the resignation; I'd been chewing on it for two weeks."_ ([[note-2026-04-29-story-pride]])

# Notes

This is a demo file shipped with the PersonaOS examples to show the format. A real onboarding session produces four story-notes (one per facet — influence / recent-shift / deferred / strength); this demo ships two (`pride` and `deferred`) plus the cross-facet onboarding-insight that cites them, to illustrate both the inline-citation pattern and the structured `derived_from:` provenance chain on inferred entities (see [[note-2026-04-29-onboarding-insight]] and [`.personaos/schemas/_provenance.md`](../../../.personaos/schemas/_provenance.md)). Replace this file during onboarding — the real `profile/me.md` lives in your vault, not in this repo.

`locations:` is shown in the timeline-typed form (per [`.personaos/schemas/_timeline.md`](../../../.personaos/schemas/_timeline.md)) — each entry records when the user lived in a place. The legacy scalar form (`locations: [Berlin, Tbilisi]`) is still valid and the chat skill upgrades it to the array form on the first move.
