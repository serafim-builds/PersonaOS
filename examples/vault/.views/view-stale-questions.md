---
id: view-stale-questions
name: Open questions older than 30 days
query: |
  CUTOFF=$(date -u -v-30d +%Y-%m-%d 2>/dev/null || date -u -d '30 days ago' +%Y-%m-%d)
  git -C "$VAULT" grep -l '^state: open$' questions/ 2>/dev/null \
    | while read -r f; do
        opened=$(grep '^opened:' "$VAULT/$f" | head -1 | awk '{print $2}')
        [ -n "$opened" ] && [ "$opened" \< "$CUTOFF" ] && echo "$f"
      done \
    | sort
---

# Open questions older than 30 days

Open questions (`state: open`) whose `opened:` date is at least 30 days in the past — dilemmas hanging without resolution. Surface during weekly recap to either resolve, abandon, or convert to a goal.

The `state: open` filter only matches the scalar form. A question whose state has been timeline-upgraded (e.g. previously resolved then reopened) won't match this regex even if its latest entry is `value: open`; edit the recipe in place if your vault sees many state reversals.

The 30-day cutoff is computed against today's date in UTC.
