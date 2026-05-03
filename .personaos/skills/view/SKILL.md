# Skill: view

**Invoke when:** the user asks `/view <name>`, `/view`, "show view <name>", "load <name> view", "run <name> view", "what views do I have?" — or in Russian: «покажи view <name>», «загрузи view <name>», «запусти <name>», «какие у меня views?» — or any equivalent in any language. Frequency-agnostic; invoke on demand.

**Goal:** read a stored markdown query file from `<vault>/.views/`, execute the bash recipe in its frontmatter `query:` field against the vault, and render the result. With no name argument, list every available view. Read-only: no writes, no bookkeeping bumps, no proposals to author or modify view files (those happen via direct user edit).

This skill mirrors `consent-audit` (read-only audit) and `lint` (read-only structural check) precedents — same shape, different lens. The convention is documented in [`PERSONAOS.md §3`](../../../PERSONAOS.md) and [`§4 LOOKUP`](../../../PERSONAOS.md).

## Steps

### 1. Resolve the vault and the view file

Per [`PERSONAOS.md §2`](../../../PERSONAOS.md). The view directory is `<vault>/.views/`.

- **Trigger carries a name** (`/view active-blockers`, "show view active-blockers"): normalise the name. Strip a leading `view-` if the user typed it; the canonical filename is `<vault>/.views/view-<slug>.md`. Exact match only — do not fuzzy-fall to similar names.
- **Trigger has no name** (`/view`, "what views do I have?"): jump to §5 list mode.

### 2. Empty / missing directory or file

If `<vault>/.views/` is missing or contains no `view-*.md` files, print one line in the user's language and stop:

> "no views defined yet — see [`PERSONAOS.md §4 LOOKUP`](../../../PERSONAOS.md) "Stored views" for the convention. Add a recipe at `<vault>/.views/view-<slug>.md`."
> "пока нет ни одного view — см. [`PERSONAOS.md §4 LOOKUP`](../../../PERSONAOS.md) раздел «Stored views»; добавь recipe в `<vault>/.views/view-<slug>.md`."

If a name was given but `<vault>/.views/view-<slug>.md` is missing while other views exist, print one line citing `/view` (no args) for discovery:

> "no view named `view-<slug>` — try `/view` to list available recipes."
> "view `view-<slug>` не найден — попробуй `/view`, посмотри что есть."

### 3. Parse frontmatter

`head -60 <vault>/.views/view-<slug>.md` to read frontmatter. Required fields: `id`, `name`, `query` (multi-line bash). If `query:` is missing or empty, print one line citing the convention:

> "view `view-<slug>` is missing the `query:` block — see [`PERSONAOS.md §4 LOOKUP`](../../../PERSONAOS.md)."

Do not auto-edit. The user owns the recipe.

### 4. Execute and render

Evaluate the `query:` bash block in a subshell with `VAULT=<resolved vault path>` exported. Capture stdout and exit code.

- **Exit non-zero**: surface stderr inline and stop. Do not render partial stdout — the user should see the failure explicitly.
- **Exit 0, empty stdout** (empty case): print one line in the user's language and stop.
  > "no entities match `[[view-<slug>]]` today — see the recipe for the query spec."
  > "сейчас никаких совпадений по `[[view-<slug>]]` — смотри сам recipe для запроса."
  No padding, no suggestions to broaden the query (the user owns the recipe).
- **Exit 0, non-empty stdout**:
  - **Entity-id paths** (every line shaped `<dir>/<id>.md`): render as a two-column markdown table — id wiki-link → first non-empty `name:` from the file's frontmatter (fall back to basename if no `name:` field). Preserve the recipe's line order; do not re-sort.
  - **Other shapes** (anything else): render the raw stdout as a fenced code block.
  - Append a one-line provenance footer in the user's language: `view: [[view-<slug>]] · <N> result(s)` / `view: [[view-<slug>]] · <N> результат(ов)`.

If the result has more than 50 rows, ask one short clarification ("show only the first 50?" / "показать только первые 50?") — see Invariants for the one-follow-up budget. Otherwise silent.

### 5. List mode (no-name trigger)

`ls <vault>/.views/view-*.md 2>/dev/null | sort`. For each file, `head -10` to read frontmatter `id` and `name`. Render one Markdown table:

```
| # | id | name |
|---|---|---|
| 1 | [[view-active-blockers]] | Active blockers |
| 2 | [[view-orphan-people]] | Orphan people in active goals |
| 3 | [[view-stale-questions]] | Open questions older than 30 days |
```

One trailing line in the user's language: `<N> stored view(s). Run with /view <slug>; recipes live under <vault>/.views/.`

If the directory is empty or missing, fall back to §2.

## Invariants for this skill

- **Read-only.** No vault writes. No commits. No bookkeeping bumps — `last_surfaced` and `surfaced_in` are not touched. Running a view is not a surfacing event in the rotation-memory sense of [`PERSONAOS.md §5 #9`](../../../PERSONAOS.md) — the user is querying their own graph, not having the agent re-cite entities.
- **Recipes are user-curated.** The skill never proposes to create, edit, or rename a view file. Authoring happens via direct user edit (Obsidian, `vim`, etc); the skill is the runtime, not the authoring surface.
- **The bash block is opaque.** The skill does not parse, validate, or rewrite the `query:` content. It runs the block in a subshell and renders stdout. If the recipe is broken, the failure surfaces verbatim — user fixes the file.
- **`$VAULT` is the only injected variable.** Recipes assume `$VAULT` is the resolved vault root and otherwise rely on the user's shell environment. Recipes are intentionally shell-tied — not a portable DSL.
- **Empty case cites the recipe, not generic advice.** "no entities match `[[view-<slug>]]` today" wikilinks the view file so the user can open and inspect it; the skill never suggests broadening the query.
- **Frontmatter English, body any language, slugs English** per [`PERSONAOS.md §8`](../../../PERSONAOS.md). The `query:` block itself is bash and stays English.
- **Defaults stay implicit** ([`PERSONAOS.md §5 #4`](../../../PERSONAOS.md)). Optional `created:` / `updated:` are not written when missing; do not auto-stamp them.
- **One-follow-up budget.** At most one short clarification ("show only the first 50?", "rerun with stderr suppressed?") per invocation. Two or more is pushy.
- **Sample copy is in the user's language.** Match the language of the trigger utterance; the table itself (column headers, ids) stays language-neutral.
