---
id: view-active-blockers
name: Active blockers
query: |
  git -C "$VAULT" grep -l '^state: active' goals/ 2>/dev/null \
    | while read -r f; do
        git -C "$VAULT" grep -q -- '- blocked_by:' "$f" && echo "$f"
      done \
    | sort
---

# Active blockers

Goals with `state: active` carrying any `blocked_by:` typed edge — work that can't move forward until something else resolves. Run before sprint planning to see what's stuck.

The recipe assumes the scalar `state:` form. Goals whose state has been upgraded to a timeline array (per `_timeline.md`) won't match this regex; edit the recipe in place when that becomes a real concern.

An empty result is the load-bearing answer: nothing is blocked.
