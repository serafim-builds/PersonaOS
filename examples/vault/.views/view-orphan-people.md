---
id: view-orphan-people
name: Orphan people in active goals
query: |
  active_goals=$(git -C "$VAULT" grep -l '^state: active' goals/ 2>/dev/null)
  [ -z "$active_goals" ] && exit 0
  for f in $active_goals; do
    grep -hoE '\[\[person-[a-z0-9-]+\]\]' "$VAULT/$f" 2>/dev/null | tr -d '[]'
    grep -hoE 'person-[a-z0-9-]+' "$VAULT/$f" 2>/dev/null
  done \
    | sort -u \
    | while read -r pid; do
        [ -f "$VAULT/people/${pid}.md" ] || echo "${pid}  (no file)"
      done
---

# Orphan people in active goals

People referenced by id (`[[person-foo]]` body wiki-link or `links: [..., person-foo]` frontmatter array) inside any active goal but missing a `people/person-foo.md` file. Surface to either create the missing person entity or remove the dangling reference.

Output is `<id>  (no file)` rather than a path — orphans don't have a path to wikilink to.

This is intentionally narrow: it only walks active goals. Orphan references from notes, events, or paused / done goals are out of scope; widen the recipe if your vault has a different orphan profile.
