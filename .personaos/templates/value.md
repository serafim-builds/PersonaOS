---
id: value-<slug>
type: value
name: <DISPLAY_NAME>
weight: <core | important | aspirational>
created: <YYYY-MM-DD>
tags: []
links: []
---

<!--
The values/ directory is the canonical list of the user's stated principles
(single-user system — no profile back-pointer or members: array, mirroring
metric/'s 1:1-with-user pattern). `weight:` is a scalar — drop the
field entirely if the user did not signal importance. When `source: inferred`
(agent-extracted from a story or other evidence), pair it with non-empty
`derived_from: [<entity-ids>]` per .personaos/schemas/_provenance.md.
-->


# Statement

<The user's verbatim quote, ≤2 contiguous sentences. The exact words; no edits, no summary, no translation. This is the stated commitment the `confront` skill anchors against.>

# Examples of alignment

<Wiki-links to events / notes where the user upheld this principle. One bullet each; agents append on `chat` CONNECT routing of "I lived up to X" utterances. May be empty at first.>

# Examples of violation

<Wiki-links to events / notes where the user crossed this principle. One bullet each; agents append on `chat` CONNECT routing of "I broke X today" utterances. Precomputed gap evidence — `confront` reads this section to skip re-deriving the gap from raw activity. May be empty at first.>
