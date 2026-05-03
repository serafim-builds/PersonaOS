---
id: profile-me
type: profile
name: <DISPLAY_NAME>
locations: [<city-or-region>]
tags: []
links: []
created: <YYYY-MM-DD>
updated: <YYYY-MM-DD>
---

<!--
`locations:` is timeline-typed (see `.personaos/schemas/_timeline.md`). Each element may be either
a scalar string (legacy form, current locality) or `{from, value, note?}` (interval form). New
files seed scalars; the chat skill upgrades the relevant element to the interval form on the
first move.
-->


# About

<One or two sentences in the user's own words.>

# Identity

<Roles, professions, self-described identity. Bullet list is fine. May be empty after onboarding if Phase 4a `occupation` was skipped — `chat` will fill ambient as facts surface.>

# Interests

<What the user spends time on. Each interest can later become its own entity. May be empty after onboarding if Phase 4a `week-rhythm` and `likes-dislikes` were skipped — `chat` will fill ambient as facts surface.>

<!--
Stated principles (values) live as typed entities under `<vault>/values/value-<slug>.md`,
not as a profile section. The `confront` skill iterates that directory to anchor the
stated side of the gap signal (see `.personaos/schemas/value.json` and
`.personaos/algorithms/confrontation-threshold.md`).
-->

# Biases

<Recurring tilts the user shows in their stories. Phrased as observations, not diagnoses ("Tends to defer to authority figures", not "Defers to authority"). Each bullet cites a verbatim quote and source story-note, same format as Values. May be empty after onboarding — `chat` adds biases over time as patterns surface across multiple interactions.>

# Skills

<Strengths the user names or that a story plainly demonstrates. Same citation format.>

# Notes

<Anything else worth recording at first pass. Move into richer entities as the vault grows.>
