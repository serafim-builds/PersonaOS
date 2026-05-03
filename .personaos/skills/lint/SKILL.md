# Skill: lint

**Invoke when:** the user asks to "lint", "check vault integrity", "audit vault structure", "проверь когерентность", "проверь vault", "что сломано", "audit graph", "vault health" — or any equivalent phrasing in any language for a structural integrity check. Frequency-agnostic; invoke on demand.

**Goal:** run the coherence linter (`.personaos/hooks/coherence.py`) against the resolved vault, present its output verbatim, then offer the user concrete follow-up actions per finding type. The skill **never writes** to the vault. Any fix the user accepts routes back through `chat` as a normal REMEMBER / CONNECT / RECONCILE flow with its own commit per D2.

The linter covers six categories (see [`.personaos/schemas/_edges.md`](../../schemas/_edges.md) and the `coherence.py` source for the rules):

- **dangling** — `[[X]]` body links, `links: [...]`, or `edges: [{type: X}]` where `X.md` does not exist anywhere in the vault.
- **orphans** — entities with no incoming references. `profile-*`, `permission-*`, and unexpired `note-*` are exempt.
- **stale_goals** — `goal-*.md` whose current state is `active` (scalar or latest timeline entry) with no activity (file mtime, last commit, or mention from another file) in the last `LINT_STALE_DAYS` days.
- **permissions** — active `permission-*.md` whose `links:` or `edges:` reference a missing entity. Stricter than the generic `dangling` check because the consent layer is load-bearing.
- **bidirectional** — declared inverse-pair (`triggers` ↔ `caused_by`) or symmetric (`relates_to`) edges that lack the reciprocal on the target. Only types annotated in [`_edges.md` "Inverses and symmetry"](../../schemas/_edges.md) participate.
- **provenance** — `derived_from: [...]` ids that don't resolve. Skipped by default; auto-promotes to `warn` the moment any file in the vault carries `derived_from:`. Pairs with the future provenance work.

## Steps

### 1. Resolve the vault

Per `PERSONAOS.md` §2 (env, then `<product>/.env`). The script handles resolution itself; you only need the path so you can pass it back to the user in step 4.

### 2. Run the linter

```bash
python3 <product>/.personaos/hooks/coherence.py --vault <vault>
```

`<product>` is the directory containing this `personaos/` clone (the parent of `.personaos/`). The linter prints a human-readable report to stdout and exits with:

- `0` — no findings, or only `warn`-severity findings
- `1` — at least one `error`-severity finding
- `2` — internal error (vault not found, bad invocation)

You do not need to parse stdout or stderr; just relay them. If you also want a structured summary for your own reasoning, run with `--json` after the human-readable run. Do not show JSON to the user unless they ask.

### 3. Present the output

If exit `0` and stdout is empty: tell the user, in their language, that the vault is clean.

> "vault чистый — никаких структурных проблем не вижу." / "vault is clean — no structural issues."

If findings are present: print the linter's stdout verbatim. The format is already human-readable; don't re-summarise. Then move to step 4.

### 4. Offer follow-up per finding type

For each distinct check that surfaced a finding, propose at most one concrete next action and **wait for the user**. This is offer, not auto-execute.

| Check | Offer |
|---|---|
| `dangling` | "Want me to remove the broken reference, or create the missing entity?" — on accept, route to `chat` (REMEMBER for create, RECONCILE for remove). |
| `permissions` | Same as `dangling`, but flag urgency: "this active permission references a missing entity — the consent layer trusts these refs." |
| `orphans` | "Should I delete this expired note, or do you want to link it from somewhere?" — on accept, route to `chat` (delete = destructive op, gated; link = REMEMBER on the source entity). For non-note orphans, just ask "still relevant?". |
| `stale_goals` | "Still active? Mark as `paused` / `done` / `abandoned` with a timeline entry?" — on accept, route to `chat` for a Timeline-field change (per `_timeline.md`). |
| `bidirectional` | "Add the missing `caused_by` (or `relates_to`) edge on `<target>`?" — on accept, route to `chat` for a typed-edge CONNECT. Sometimes the asymmetry is intentional ("yes, only one direction" — accept and move on without writing). |
| `provenance` | "The `derived_from:` chain is broken — drop the missing id, or restore the source note?" — on accept, route to `chat`. |
| `parse` | "Frontmatter on `<file>` failed to parse — open it and fix manually." Do not auto-edit. |

If the user accepts a fix, hand off to `chat` for the actual write (CLASSIFY → LOOKUP → BRANCH → COMMIT). Each accepted fix lands as one commit per D2.

### 5. Wrap up

Tell the user where the linter lives and how to invoke it without the agent:

> "Run it any time with `python3 <product>/.personaos/hooks/coherence.py --vault <vault>`. The pre-commit hook runs the same checks on each vault commit if you installed it during onboarding (`<vault>/.git/hooks/pre-commit`)."

If the user wants to install the hook now (or re-install after moving the product clone), invoke `python3 <product>/.personaos/hooks/coherence.py --install-hook --vault <vault>` (add `--force` to overwrite an existing hook). This is a tooling install, not a vault write — the prompt rule for vault init does not apply.

### Configuration toggles

The user can override default severities in `<product>/.env`:

```
LINT_DANGLING=error
LINT_PERMISSIONS=error
LINT_ORPHANS=warn
LINT_STALE_GOALS=warn
LINT_BIDIRECTIONAL=warn
LINT_PROVENANCE=skip
LINT_STALE_DAYS=30
LINT_INSTALL_HOOK=1
```

If a user reports false positives, point them at these — set the noisy check to `warn` (downgrade from blocking) or `skip` (silence entirely). Don't edit `.env` on their behalf without an explicit ask.

## Invariants for this skill

- **Read-only.** The skill itself never writes to the vault. The only file system changes happen via `--install-hook` (writes a git hook outside the vault tree) and via downstream `chat` flows the user explicitly accepts.
- **Pass output verbatim.** The linter's report is already terse and structured; do not re-summarise, re-translate, or re-rank. Russian-language users see English check names — that's intentional, slugs are English per `PERSONAOS.md` §8.
- **One offer per check, not one per finding.** A vault with twelve dangling links should produce one "want me to fix dangling links?" offer, not twelve. After the user accepts, walk the findings together.
- **Disambiguation is not consent.** When the linter surfaces a stale goal, asking "paused / done / abandoned?" is RECONCILE-style disambiguation per `PERSONAOS.md` §5 #2 — fine. Asking "save this fix?" before each `chat`-routed write would violate §5 #1 ambient writes.
- **Never auto-promote `error`-severity findings to fixes without user input.** Surface, offer, wait. The linter's job is to report; the user's job is to decide.
- **Hook install is not a vault write.** `--install-hook` writes to `<vault>/.git/hooks/pre-commit`, which is outside the vault's content tree. No commit, no consent prompt beyond "install it?" yes/no during onboarding. Re-install on demand via the wrap-up step is also not a gated operation.
- **The linter's exit code is the source of truth on pass/fail.** Don't re-derive pass/fail from stdout — pre-commit hooks read exit codes.
- **Frontmatter is English; body is whatever language the user prefers.** Linter messages are English; the skill's spoken responses follow the user's language.
