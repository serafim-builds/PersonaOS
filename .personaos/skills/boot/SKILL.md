# Skill: boot

**Invoke when:** the user opens a new conversation. Run on the first user turn, **before** responding to whatever they said. If you have already classified the vault state earlier in this conversation, do not re-run — the result is stable for the session.

**Goal:** resolve the vault path, classify its state into `EMPTY` / `MINIMAL` / `HEALTHY`, and route the conversation accordingly. `boot` itself never writes to the vault. Any downstream write happens via `onboard` (gated init), `chat` (ambient writes per `PERSONAOS.md §5 #1`), or a specifically-invoked skill (`brainstorm`/`insight`/`confront`/`bridge`).

This skill is the single owner of session-start vault detection. The trigger condition for `onboard` ("EMPTY vault on first interaction") is delegated here.

## Steps

### 1. Resolve vault path

Use the resolution rules in `PERSONAOS.md` §2 — do not duplicate them. The output of this step is a single absolute path `<vault>` (e.g. `/Users/<user>/PersonaOS-vault`).

Do not create the directory in this step. `boot` never writes.

### 2. Probe (deterministic checks)

Run these checks. Do not parse content; presence/absence is enough.

- `<vault>` exists as a directory
- `<vault>/.git` exists as a directory
- `<vault>/profile/me.md` exists as a file
- At least one story-note: `find <vault>/notes -name 'note-*-story-*.md' 2>/dev/null | head -1` returns a path
- At least one person file: `find <vault>/people -name '*.md' 2>/dev/null | head -1` returns a path
- Commit count: `git -C <vault> log --oneline 2>/dev/null | wc -l` (treat missing repo as `0`)

### 3. Classify

Apply the truth table strictly. No fuzzy judgement.

| State | Condition |
|---|---|
| **EMPTY** | `<vault>` missing, OR `<vault>/.git` missing, OR `<vault>/profile/me.md` missing |
| **MINIMAL** | `<vault>/profile/me.md` exists AND no story-note AND no person file AND commit count ≤ 1 |
| **HEALTHY** | `<vault>/profile/me.md` exists AND (story-note exists OR person file exists OR commit count > 1) |

If the user's vault directory exists but has no `.git`, classify as EMPTY and route through §2 of `PERSONAOS.md` (ask before initialising the repo). Do not silently `git init`.

### 4. Branch

Three branches. Each branch has sub-cases depending on whether the user's first message contains a **substantive intent** (a clear ask: capture a fact, run a query, start onboarding, brainstorm, etc.) or is a **bare greeting** (`hi`, `hello`, `what's up`, empty hello — recognize equivalents in any language).

#### 4a. EMPTY

**Sub-case: bare greeting.**
> "I don't see a vault at `<path>`. Want me to create it and run onboarding (~30 min)? It's a short story interview that builds your initial profile."

On consent → invoke `onboard` (which performs the §2 init and runs the interview).
On refusal → acknowledge briefly; wait for further input. Do not push.

**Sub-case: substantive intent that is itself an onboarding ask** (`let's start`, `set up PersonaOS`, `run onboarding` — or equivalent in any language).
Skip the menu. Confirm the path and invoke `onboard` directly.

**Sub-case: substantive intent that is not onboarding** (e.g. `remember Alex is my new neighbor`, `what did I say about my goals?`).
Offer two paths and let the user choose:
> "I don't see a vault at `<path>`. Two options:
>  1. Create the vault and run onboarding (~30 min), then handle this. Best long-term — onboarding seeds the graph with stories that future answers can cite.
>  2. Create a minimal vault now (just `mkdir -p`, `git init`, three subdirectories) and handle this immediately. Run onboarding later when you have time.
>  Which?"

- Option 1 → invoke `onboard`. Defer the user's substantive intent until onboarding completes (mention it: "I'll come back to Alex once we're done").
- Option 2 → perform `PERSONAOS.md` §2 init steps (with consent prompt as required — vault init is gated per `PERSONAOS.md §5 #1`), then route the substantive intent into `chat`. **Do not** mark onboarding as complete; the next session's `boot` will classify as MINIMAL and may suggest finishing it.

#### 4b. MINIMAL

Single line of context plus three options, regardless of whether the first message was a greeting or substantive:
> "Vault is initialised but onboarding wasn't completed (no stories or people yet). Options:
>  (a) finish onboarding now,
>  (b) capture an ad-hoc note,
>  (c) just answer your question — I'll have less to draw on."

- (a) → invoke `onboard`. (Its Step 1 will gracefully exit if `profile/me.md` already exists; you may need to suggest editing the profile manually or jump to a later step. Treat the duplicate-profile case per the existing onboard skill — do not work around it here.)
- (b) → invoke `chat` to capture the fact ambient.
- (c) → invoke `chat` for the ANSWER branch. Be honest about thin data; do not fabricate.

If the first message was substantive, fold the offer into the answer rather than blocking on it: address the intent first, then surface MINIMAL state in one sentence.

#### 4c. HEALTHY

**Sub-case: substantive intent.**
Stay silent on vault state. If the message matches a specific skill trigger (`brainstorm` / `insight` / `confront` / `bridge` / `recap` / `triage` / `consent-audit` / `view`), invoke that skill. Otherwise — for any non-skill turn — invoke `chat` (the default catch-all handler for free-form turns; see [chat/SKILL.md](../chat/SKILL.md)). No preface, no telemetry. The `§9` tone rule wins.

**Sub-case: bare greeting.**
Invoke `chat` with the ANSWER branch — it handles smalltalk naturally without forcing a vault probe. `chat` may surface a one-line orientation ("vault has N notes, M people, what's on your mind?") or just answer conversationally; that decision lives in `chat`, not here.

**Stale-notes nudge (both sub-cases above).** After the dispatched skill or chat returns its primary response — for both substantive intent and bare greeting — run this probe once per conversation:

1. Read `TRIAGE_NUDGE_THRESHOLD` from `.env` in the product directory. Default `5` when unset. If `0`, skip this step entirely.
2. List candidates with `find <vault>/notes -maxdepth 1 -type f -name 'note-*.md'`. For each, `head -20 <path>` to read frontmatter and parse `expires:`. Apply the same skip rules as `triage` SKILL §1:
   - `expires: never` → skip (user override).
   - `expires: <YYYY-MM-DD>` and date `>= today` → skip (still in TTL window).
   - `expires: <YYYY-MM-DD>` and date `< today` → count.
   - Missing or unparseable `expires:` → count.
3. If the count `N >= TRIAGE_NUDGE_THRESHOLD`, append one trailing line in the user's language (matched from their first message), separated from the dispatched response by a blank line:
   > `<N> stale notes — run /triage?`
   > `<N> просроченных заметок — запустить /triage?`
4. Soft, non-blocking — no preface, no question to the user, no telemetry. Same shape as the optional "I'll come back to X" deferral in §4a Sub-case 3. The nudge is the *last* line of the response.

### 5. Hand off

After branching, control passes to the relevant skill or to the standard §4 protocol. `boot` itself ends here. It does not run again in this conversation.

## Invariants

- **`boot` never writes to the vault.** Not even `mkdir` or `git init`. Those are §2 actions that downstream branches trigger with explicit consent.
- **Run once per conversation.** If you cannot recall having classified the vault in this conversation, classify now. Do not store a flag in the vault (would violate §5).
- **Deterministic probe only.** No content parsing, no inference about "richness" beyond the truth table.
- **Respect §9 tone on HEALTHY + substantive intent.** Silent routing — no acknowledgement that `boot` ran.
- **Respect §5 #1 on EMPTY.** Never silently create the vault. Vault initialization is one of the three gated operations — always ask before `mkdir + git init`.
- **HEALTHY default routes to `chat`.** Any non-skill turn against a HEALTHY vault → `chat`. Specific skill invocations (`brainstorm`, `insight`, `confront`, `bridge`, `recap`, `triage`, `consent-audit`) match before falling through to `chat`.
- **Stale-notes probe runs at most once per conversation.** Same gate as the §3 classification probe — if you cannot recall having run it in this conversation, run it now. Threshold lives in `.env` as `TRIAGE_NUDGE_THRESHOLD` (default `5`, `0` disables). Counted-note skip rules mirror `triage` SKILL §1 verbatim.
- **Sample copy is in the user's language.** Match the language of their first message. Structural state names (`EMPTY` / `MINIMAL` / `HEALTHY`) stay English when you reason about them, but do not surface those words to the user — translate to natural prose.
- **Do not enumerate every skill.** Hint at 2–3 productive next moves; let the user reach for what they want.
- **Don't fabricate state.** If the probe is ambiguous (e.g. a permissions error reading `<vault>`), surface that to the user verbatim instead of guessing.
