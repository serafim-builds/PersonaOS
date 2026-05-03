---
id: org-<slug>
type: org
name: <DISPLAY_NAME>
kind: <company | community | school | nonprofit | client | partner>
created: <YYYY-MM-DD>
tags: []
links: []
---

<!--
Affiliation lives on the person/profile side as a typed `works_at:` edge (see
`.personaos/schemas/_edges.md`). Org files do NOT carry a back-pointer or a
members: array — the inverse direction is grep-computable:
`git -C <vault> grep -l 'works_at: org-<slug>'`.
-->


# About

<One or two sentences on what the org is and how the user is connected to it.>

# Connections

<Wiki-links to people associated with the org, e.g. [[person-anna-k]], [[person-bob]]. The structural channel is `works_at:` on the person side; these wiki-links are ambient mention only.>

# Notes

<Anything else: history, context, open threads.>
