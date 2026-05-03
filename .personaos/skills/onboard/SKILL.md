# Skill: onboard

**Invoke when:** the user asks to start, set up, onboard, or begin using PersonaOS — or when invoked by `boot` for an EMPTY vault.

**Goal:** create the user's vault, run a short two-phase interview (~5 min factual baseline + ~20 min story interview), then synthesise and write all entities ambient — story-notes, any clearly-named people, profile, and an optional cross-story insight — every value/bias/skill backed by a verbatim quote linked to its source story-note.

This skill follows the protocol in `PERSONAOS.md` (CLASSIFY → LOOKUP → BRANCH → COMMIT). Vault writes are ambient (`PERSONAOS.md §5 #1`) — the agent does not ask "Save this?" before writes. Vault initialization (Step 1d) is the only gated operation in this skill. Forms ask for clichés; direct factual questions plus stories yield real data.

## Steps

### 1. Resolve the vault path

This step has two phases: **detect** existing config, then **ask** if nothing is set.

#### 1a. Detect

Apply `PERSONAOS.md` §2 resolution (env, then `.env` in the product directory).

- If a value was found, expand it (absolute / `~` / relative-to-product-dir per §2). Tell the user:

  > "I'll use the vault at `<resolved-absolute-path>` (set in `<env source>` — env var or `.env`). Proceed, or change it?"

  On "proceed" → check the gating clause below, then continue to Step 2. On "change" → fall through to 1b.
- If nothing was found, fall through to 1b.

**Gating clause:** if `<vault>/profile/me.md` already exists, do not continue with onboarding. Tell the user: "You already have a profile at `<path>`. Use the `chat` skill to add more, or open the file directly to edit." Then stop.

#### 1b. Ask (only if 1a found nothing, or the user said "change")

Present the mode choice. Use the user's language; keep example paths verbatim:

> "Where should I put your vault?
>
> **(1) In-repo — `.vault/` inside this product directory** (recommended)
>     Stays inside the clone. Gitignored at product level — won't get pushed. The product ships `.claude/settings.json` so Claude Code skips per-edit approval prompts. Pick this unless you'd be uneasy having your personal markdown files inside the same directory tree as the product.
>
> **(2) External — `~/PersonaOS-vault`**
>     Lives in your home directory, separate from this product clone. Updating PersonaOS never touches your data. If you use Claude Code, you may see per-edit approval prompts when I write to the vault — run `/permissions` and add allow rules for your vault path if it bothers you.
>
> **(3) Custom path** — give me an absolute path, a `~`-path, or a relative path inside this product directory.
>
> Pick 1, 2, or 3."

Resolution per choice:

- **(1)** → resolved path is `<product-dir>/.vault`. Persist `PERSONAOS_VAULT_PATH=.vault`.
- **(2)** → resolved path is `~/PersonaOS-vault` (i.e. `$HOME/PersonaOS-vault`). Persist `PERSONAOS_VAULT_PATH=~/PersonaOS-vault` (literal `~`, not expanded).
- **(3)** → ask for the path. Validate per `PERSONAOS.md` §2: absolute, `~`, or relative-to-product-dir. Reject `..`-traversal that escapes the product directory; on rejection, re-ask. Persist the user's verbatim string (do not expand `~` or resolve relative before writing — the literal value goes into `.env` so it stays portable across machines).

#### 1c. Persist to `.env`

After the user picks, write the chosen `PERSONAOS_VAULT_PATH=<value>` line to `<product-dir>/.env`:

- If `.env` does not exist, create it with that single line.
- If `.env` exists and contains a `PERSONAOS_VAULT_PATH=` line, replace that line.
- If `.env` exists without that key, append the line.

Do not echo or log other contents of `.env`. `.env` is gitignored at product level.

Tell the user:

> "Saved `PERSONAOS_VAULT_PATH=<value>` to `<product-dir>/.env`. Future sessions will use this automatically."

#### 1d. Confirm and proceed

Show the **fully resolved absolute** path one final time:

> "I'll create your vault at `<resolved-absolute-path>`. Proceed?"

This is one of the three gated operations in PersonaOS (`PERSONAOS.md §5 #1`) — vault init requires explicit consent because it touches the filesystem outside the vault and starts a new git repo.

On confirmation → Step 2. On refusal → stop; the `.env` line stays (the choice is recorded; only directory creation is gated).

### 2. Initialize the vault

After consent:

```bash
mkdir -p <vault>
cd <vault> && git init -q
```

Write a minimal `<vault>/.gitignore`:

```
.DS_Store
```

Create the entity directories:

```bash
mkdir -p <vault>/profile <vault>/people <vault>/goals <vault>/values <vault>/notes <vault>/permissions
```

Make the bootstrap commit:

```bash
git -C <vault> add .gitignore profile people goals values notes permissions
git -C <vault> commit -q -m "init vault"
```

(Empty directories aren't tracked by git on their own — placeholder `.gitkeep` files are acceptable if you want the structure visible before any content lands.)

#### 2a. Offer the coherence pre-commit hook

After the bootstrap commit, unless `LINT_INSTALL_HOOK=0` is set in `<product-dir>/.env`, ask once:

> "Install the coherence-lint pre-commit hook? It runs structural checks on each vault commit (dangling links, broken permissions, missing inverse edges, stale active goals) and blocks commits with broken state. You can opt out and run `/lint` manually instead."

- On consent → `python3 <product-dir>/.personaos/hooks/coherence.py --install-hook --vault <vault>`. The script writes `<vault>/.git/hooks/pre-commit` with an absolute path to itself.
- On refusal → say nothing further; the user can re-run the install command any time, and `/lint` still works without the hook.

This sub-step is not a vault content write — the hook lives under `.git/hooks/`, not in the vault tree. The single yes/no prompt is the only consent gate for this install. `LINT_INSTALL_HOOK=0` in `.env` skips the prompt entirely (useful for automation / repeat onboardings).

### 3. Pre-interview anchor

Ask only two things in a single turn, in the user's language of choice:

- **Display name** — what they want to be called (any language; becomes `name:` in the profile)
- **Conversation language** — the language they'd like to use for the interview

Hold both in conversational memory. **Do not write anything to the vault yet.**

Then briefly frame what comes next:

> "I'll ask five quick factual questions (couple of minutes), then four short stories from your life (about twenty minutes). Skip any prompt freely. Ready?"

Tell the user explicitly: interview content lives in conversational memory only until synthesis. If the session crashes mid-interview, we'll re-do it from scratch.

### 4. Interview

Two phases: **factual baseline** (4a — direct questions, fills `# Identity` / `# Interests` / people) and **story interview** (4b — narrative facets, yields values / biases / skills with verbatim quotes).

#### 4a. Factual baseline

Five direct questions in a single short pass. Use the user's chosen interview language.

| # | Facet slug | Prompt |
|---|---|---|
| 1 | `occupation` | "Чем ты занимаешься? Профессия, основная активность." / "What do you do? Your role, main activity." |
| 2 | `week-rhythm` | "Как складывается обычная неделя — не идеальная, а реальная?" / "What does a typical week look like — not the ideal one, the actual shape?" |
| 3 | `top-people` | "Топ-3 людей, с кем чаще всего общаешься. Имя и кто это для тебя." / "Top three people you talk to most. Name and who they are to you." |
| 4 | `likes-dislikes` | "Что регулярно делаешь и любишь? Что регулярно делаешь и не очень?" / "What do you do regularly and enjoy? What do you do regularly and don't?" |
| 5 | `location` | "Где живёшь — город, ритм?" / "Where do you live — city, pace?" |

Localize the prompts at runtime to the user's chosen interview language; store the English facet slug regardless.

Rules during 4a:

- One prompt at a time. Acknowledge briefly. **Do not** synthesise or comment.
- Skip is always available. Skipped facets simply produce no content for the corresponding profile section.
- Record verbatim responses in working memory keyed by facet slug. **No vault writes during 4a.**
- For `top-people` (#3), record the names + relations the user gives. These become candidate `person-*.md` files in §5.

#### 4b. Story interview

Four prompts in fixed order. Each yields one story-note + extracted values/biases/skills with verbatim quotes.

| # | Facet | Prompt |
|---|---|---|
| 1 | `influence` | "Whose opinion matters to you most, and why that person?" |
| 2 | `recent-shift` | "What's recently changed for you, or what's on your mind right now?" |
| 3 | `deferred` | "Is there something you've been meaning to do for a while and keep putting off? What is it, and what's in the way?" |
| 4 | `strength` | "What's something other people tell you you're good at — or come to you for — that feels easy to you?" |

Localize the prompts at runtime to the user's chosen interview language; store the English facet slug regardless.

Rules during 4b:

- One prompt at a time. Use the user's chosen language.
- Acknowledge briefly. **Do not** synthesise, label, interpret, or reflect aloud during the interview — interpretation contaminates later extraction.
- At most **two** brief follow-ups per prompt, and only when the response is too thin to extract anything (rule of thumb: <3 sentences or no concrete moment named). Stop the moment a concrete scene exists. No "why" laddering, no therapist mode.
- Skip is always available: "skip" (or its equivalent) / silence after one nudge → mark the facet skipped, move on. Skipped facets produce no story-note.
- Record the verbatim user response in working memory keyed by facet slug. **No vault writes during 4b.**

### 5. Synthesise and write all (ambient)

After the last prompt (or early termination), run a single synthesis pass and then write all files ambient — no manifest, no per-entity confirmation. The user sees the recap in §6 once everything is committed.

#### 5a. Build story-notes (in reasoning, then write)

For each non-skipped facet from 4b, prepare one `notes/note-<YYYY-MM-DD>-story-<facet>.md`:

```yaml
---
id: note-<YYYY-MM-DD>-story-<facet>
type: note
title: Story — <facet label>
tags: [onboarding, story, <facet>]
links: [profile-me, <person-ids referenced in body>]
# Add edges: with - about: person-<slug> for each person the story is materially
# about (not just mentioning). See .personaos/schemas/_edges.md.
created: <YYYY-MM-DD>
expires: never
---
```

`expires: never` is intentional — story-notes are citation sources for the profile and feed future longitudinal skills. Legitimate override of the 30-day TTL default per `PERSONAOS.md` §7.

Story-notes are the **sources** of provenance, not the carriers of it: the inferred values / onboarding-insight point back to them via `derived_from:` (see [`_provenance.md`](../../schemas/_provenance.md), §5e for value files, and §5g for the cross-story insight). On the story-note side, leave the structured channel empty — `links: [profile-me]` plus the body wiki-links keep the story incoming-referenced from the profile and out of orphan findings without re-encoding the same relation as an edge. Add an `about: person-<slug>` edge per person whose presence is structural to the story (the story is *about* them — not just listing them); names that appear only as cameo references stay in `links:` or as dangling `[[person-<slug>]]` wiki-links per §5b. The reverse query "every story behind the profile" stays cheap: `git grep 'derived_from:' profile/me.md` lists the inferred entities, then walk the array.

Body:

```markdown
# Prompt

<verbatim prompt text from the table in 4b>

# Response

<verbatim user response — exact words, no edits, no summary, no translation>
```

#### 5b. Extract (in reasoning, no writes yet)

Pull from both 4a and 4b responses:

- **Identity** (from `occupation` 4a.1) — short bullet list: roles, professions, primary activity. Each bullet may cite a 4a or 4b source if the wording is verbatim.
- **Interests** (from `week-rhythm` 4a.2 + `likes-dislikes` 4a.4) — bullet list of recurring activities; positives explicit, negatives noted with `(avoids)` if user named them.
- **Locations** (from `location` 4a.5) — single line if given.
- **Values** (≤5, from 4b stories) — each is a short slug + verbatim contiguous quote (≤2 sentences) + source story-note id. If splicing required, write `[…]` — that's the user's signal that interpretation crept in. Each extracted value becomes its own `values/value-<slug>.md` entity file in §5e (with `source: inferred` + `derived_from: [<source story-note id>]`), not a row inside the profile — see §5e for shape and §5h for write order.
- **Biases / regret patterns** (from 4b) — recurring tilts, same evidence requirement. Phrased as observations, not diagnoses ("Tends to defer to authority figures", not "Defers to authority").
- **Skills** (from 4b stories or 4a `likes-dislikes`) — strengths the user names or that a story plainly demonstrates. Same citation rule.
- **People** (from 4a.3 `top-people` + any explicit names in 4b) — include only if all hold:
  1. Explicitly named (first name minimum, not "my friend" / "this guy").
  2. At least one concrete fact: relation (friend / colleague / mentor / parent / partner), role ("CEO of X", "my therapist"), or a fact about them ("she introduced me to climbing").
  3. Comes from the user's voluntary disclosure (4a.3 always qualifies).
  Otherwise leave the name as a `[[person-<slug>]]` dangling wiki-link in the story-note body — `PERSONAOS.md` §5.6 makes wiki-links first-class regardless of whether the target file exists yet.

Synthesis rule (lifted from `brainstorm`): if a section has no honest evidence, leave it short or empty. Do not pad. Empty `# Identity` / `# Biases` / `# Skills` sections are fine — `chat` will fill them ambient over time as facts surface.

#### 5c. Find the cross-story insight (reasoning only, no writes)

Across the recorded 4b responses, identify exactly one observation that connects ≥2 story-notes via a recurring tilt, contradiction, or tension across facets. This is the parallel of brainstorm's "Cross-domain insight" block (`brainstorm` SKILL.md §3), adapted: in onboarding the differentiator is the **facet structure** (influence / recent-shift / deferred / strength), not domain breadth.

**Threshold to produce an insight at all:**

- ≥3 non-skipped 4b facets, AND
- responses average ≥2 sentences each.

If either condition fails, set `insight = none` and skip §5g. The closing line in §7 will still be the open invitation; the missing insight is not announced as a failure.

**Selection criterion:** see `.personaos/algorithms/insight-ranking.md`. Onboarding-only constraint: regardless of any future permissions, onboarding stays soft — the user has had no chance to grant a `permission-confront-*` yet (`PERSONAOS.md` §10), so confrontation phrasing is disallowed in this skill.

- ✅ Acceptable: "Across influence, deferred, and strength you described moving toward people who push back — yet `recent-shift` named someone you're avoiding. Worth noticing."
- ✅ Acceptable: "In strength you describe speed; in deferred the weights are slow craft you keep delaying. Two phases or two paths?"
- ❌ Not acceptable (confrontation in onboarding): "You said craft matters but your week shows mostly meetings."

**Citation discipline:**

- ≥2 source story-notes cited via `[[note-...-story-<facet>]]` wiki-links.
- One **contiguous** quote per source (≤2 sentences). If you would have to splice across non-contiguous spans within a single story to make the pattern fit, the pattern is too weak — drop it and pick another, or set `insight = none`.

**No-echo rule.** If the user explicitly named the pattern themselves inside one of the responses, do not deliver "I noticed you do X" as if discovered. Either elevate-with-citations ("you named this directly in [[…]] — it also shows up in [[…]] and [[…]]") or pick a different pattern.

**Phrasing:**

- Always a soft question, never an assertion.
- Body language tracks the interview language; slugs and wiki-link IDs stay English (`PERSONAOS.md` §8).
- The insight should make the user pause, not nod. No flattery.

#### 5d. Build proposed person files (in reasoning)

For each person that passes the threshold in 5b, prepare `people/person-<slug>.md` from the template. The `# Context` section should wiki-link to the source (`First mentioned in [[note-YYYY-MM-DD-story-<facet>]]` for 4b people, or `Named during onboarding factual phase.` for 4a.3 people). Slug = lowercase ASCII slug of the user's name for them.

If during 4a/4b the user used multiple forms for the same person — a nickname distinct from the formal name, an alternative spelling, a transliteration (e.g. «Маша» in one moment and «Мария» elsewhere) — record those alternatives in the new file's frontmatter as `aliases: [Маша, Мария]`, stored as written. This lets future CLASSIFY/LOOKUP resolve the alternative form deterministically (`PERSONAOS.md §4` "Fuzzy name → entity"). Skip the field entirely when only one form was used — defaults stay implicit per `PERSONAOS.md §5 #4`.

#### 5e. Build proposed value files (in reasoning)

For each value extracted in §5b (≤5 from 4b stories), prepare `values/value-<slug>.md` from the value template. Slug = lowercase ASCII slug of the value name (`autonomy`, `craft`, `family-first`).

```yaml
---
id: value-<slug>
type: value
name: <slug or display label>
weight: <core | important | aspirational>   # only if importance was signalled in-utterance, otherwise omit
created: <YYYY-MM-DD>
tags: []
links: [<source story-note id>]
source: inferred
derived_from: [<source story-note id>]
---
```

`source: inferred` is mandatory — the agent extracted the value from the story; the user's verbatim words are *evidence*, not declaration of the principle as such. `derived_from:` is mandatory and non-empty per [`_provenance.md`](../../schemas/_provenance.md). `weight:` stays omitted unless the user explicitly signalled importance in the originating utterance ("non-negotiable" → `core`, "core to who I am" → `core`, "something I aspire to" → `aspirational`); auto-deriving weight from prose tone is overreach.

Body:

```markdown
# Statement

_"<verbatim contiguous quote from the source story-note, ≤2 sentences>"_

# Examples of alignment

- [[<source story-note id>]] — <one short sentence on what the user did or refused that anchored the principle>

# Examples of violation

_None recorded yet — the `chat` skill appends here as the user reports episodes that crossed this principle. The `confront` skill reads this section as precomputed gap evidence._
```

The verbatim quote is the same one that anchored the value during extraction (§5b). If splicing was required during extraction (`[…]` flagged), the value is too thin to anchor — drop it from the value-file list rather than ship a spliced statement.

#### 5f. Build proposed `profile/me.md` (in reasoning)

Frontmatter:

```yaml
---
id: profile-me
type: profile
name: <display name from step 3>
locations: [<city-or-region>, ...]   # only if 4a.5 gave one
tags: [<lowercase-ascii-slugs>]       # derived from interests/skills
links: [<story-note-ids>, <person-ids that will be created>, <value-ids that will be created>]
created: <YYYY-MM-DD>
updated: <YYYY-MM-DD>
---
```

`birth_date` is **not** asked in this flow. If a future skill needs it, it can ask separately.

Body sections, in order:

```markdown
# About
<one or two sentences in the user's own words, drawn from 4a or 4b>

# Identity
<roles / professions / self-described identity from 4a.1, bullet list. Empty if 4a.1 was skipped — chat will fill ambient.>

# Interests
<from 4a.2 + 4a.4. Empty if both skipped — chat will fill ambient.>

# Biases
- **<slug>** — _"<quote>"_ ([[note-...]])
- ...

# Skills
- **<slug>** — _"<quote>"_ ([[note-...]])
- ...

# Notes
<usually empty at first pass>
```

Stated principles do **not** appear as a body section on the profile — each value is its own entity file under `<vault>/values/` (§5e). Surface the value list to the user via §6 recap, not via a profile section. The profile's `links:` array references each new `value-<slug>` so the values stay incoming-referenced and out of orphan findings (`PERSONAOS.md §3`).

Body language tracks the user's responses; structural slugs (in `**bold**`, in `tags:`, in wiki-links) stay English per `PERSONAOS.md` §8.

#### 5g. Build proposed onboarding-insight note (only if §5c produced one)

If §5c set `insight = none`, skip this step.

Otherwise, prepare `notes/note-<YYYY-MM-DD>-onboarding-insight.md`:

```yaml
---
id: note-<YYYY-MM-DD>-onboarding-insight
type: note
title: First-session insight
tags: [onboarding, insight]
links: [profile-me, <ids of cited story-notes>]
derived_from: [<ids of cited story-notes>]
created: <YYYY-MM-DD>
expires: never
source: inferred
---
```

`source: inferred` is mandatory — this is a derived fact, not the user's verbatim words (`PERSONAOS.md` §5.4). `derived_from:` is mandatory **and non-empty** because `source: inferred` requires it (see [`_provenance.md`](../../schemas/_provenance.md)) — it lists the same story-note ids enumerated in the body `# Evidence` block, so the linter can walk the chain even without parsing prose. `expires: never` is intentional — first-session insights compound longitudinally and feed future skills. Legitimate override of the 30-day TTL default per `PERSONAOS.md` §7.

Body:

```markdown
# Observation

<one or two sentences phrasing the cross-facet pattern as a soft question, with [[wiki-links]] inline to ≥2 source story-notes>

# Evidence

- [[note-YYYY-MM-DD-story-<facet-1>]] — _"<contiguous verbatim quote, ≤2 sentences>"_
- [[note-YYYY-MM-DD-story-<facet-2>]] — _"<contiguous verbatim quote, ≤2 sentences>"_
- ... (one bullet per cited story-note)
```

`# Observation` body language follows the interview language. `# Evidence` quotes are verbatim from the source story-notes (the user's exact words in their language).

#### 5h. Write all (ambient, ordered)

Write all files in this order, one commit per file (D2 atomicity per `PERSONAOS.md` §5 #7). No manifest, no per-file confirmation — writes are ambient (`PERSONAOS.md` §5 #1).

Order:

1. **Story-notes** — for each non-skipped 4b facet, write `notes/note-<YYYY-MM-DD>-story-<facet>.md`, then `git add` + `git commit -q -m "add note-<YYYY-MM-DD>-story-<facet>"`. One commit per file.
2. **Person files** — for each person that passed §5b threshold, write `people/person-<slug>.md`, then commit `add person-<slug>`. One commit per file.
3. **Value files** — for each value extracted in §5b and shaped in §5e, write `values/value-<slug>.md`, then commit `add value-<slug>`. One commit per file.
4. **Profile** — write `profile/me.md`, then commit `add profile-me`.
5. **Onboarding-insight** — if §5c produced an insight, write `notes/note-<YYYY-MM-DD>-onboarding-insight.md`, then commit `add note-<YYYY-MM-DD>-onboarding-insight`. Otherwise skip.

This order resolves all forward references — every linking file's wiki-link targets exist on disk before the linking file commits. Story-notes precede value files because each value's `derived_from:` points back at the story-note that yielded the verbatim quote; value files precede the profile because the profile's `links:` array references each `value-<slug>`.

### 6. Recap

Once all writes are done, give the user one short recap:

```
Vault: <resolved-absolute-path>
Created: <N> story-notes, <M> person files, <K> value files, profile/me.md[, onboarding-insight]
Identity: <bullet from 5b, or "(empty — fills ambient)" if 4a.1 skipped>
Values: <slug list of created value-<slug>.md files, or "(none extracted)" if no 4b stories yielded one>
Skills: <slug list, or "(empty)">
Inspect: ls <vault> · git -C <vault> log --oneline
```

Use the user's interview language for the labels ("Создано", "Идентичность", etc.) but keep paths and slugs verbatim.

### 7. Closing line

The very last sentence of the session is the **open invitation**:

> "Поделись чем угодно — мыслью, событием, человеком, вопросом — разберусь куда положить или просто отвечу." / "Share anything — a thought, an event, a person, a question — I'll figure out where it goes or just answer."

If §5c produced an insight, prepend the insight's question as a separate first paragraph, then a blank line, then the invitation. Example:

> "По историям я заметил: <insight question phrased softly with [[wiki-links]]>. Не торопись отвечать — это просто вопрос вслух.
>
> Поделись чем угодно — мыслью, событием, человеком, вопросом — разберусь куда положить или просто отвечу."

If §5c set `insight = none`, the closing line is the invitation alone — no "I didn't draw a noticing" announcement, no "come back in a week". The vault has data; the agent is available now.

## Invariants for this skill

- **Vault init (§1d) is the only gated operation.** All other writes (story-notes, people, profile, insight) are ambient — no "Save this?" prompts, no manifest, no per-entity confirmation. This matches `PERSONAOS.md §5 #1`.
- **No vault writes during Phase 4** (the interview, both 4a and 4b). Verbatim responses live in conversational memory only until §5h.
- **Verbatim is verbatim.** The body of `# Response` in a story-note is the user's exact words — no edits, no summary, no translation. Quotes cited in each value file's `# Statement` and in the profile's `# Biases` / `# Skills` sections are contiguous spans (≤2 sentences); spliced quotes get `[…]`.
- **Each extracted value gets its own typed entity file.** `values/value-<slug>.md` with `source: inferred` and non-empty `derived_from: [<source story-note id>]` per [`_provenance.md`](../../schemas/_provenance.md). The values directory is the canonical list — no profile-side `values:` array per `PERSONAOS.md §3`. The profile's `links:` references the new value-ids so they stay incoming-referenced.
- **One commit per semantic unit.** Order: `init vault` → `add note-...-story-<facet>` × N → `add person-<slug>` × M → `add value-<slug>` × K → `add profile-me` → `add note-...-onboarding-insight` (only if §5c produced an insight). Do not batch.
- **Biases are observations, not diagnoses.** "Tends to defer to authority figures" is fine; "Defers to authority" reads accusatory in isolation. The verbatim quote keeps it grounded.
- **People threshold is strict.** Named-with-context only. Mere name-drops stay as dangling `[[person-...]]` wiki-links in story-note bodies.
- **First-session insight is default-mandatory, with one mechanical escape.** Above the threshold (≥3 non-skipped 4b facets AND responses averaging ≥2 sentences), the agent produces exactly one cross-facet observation, anchored to ≥2 story-notes via contiguous quotes, phrased as a soft question, written as `notes/note-<YYYY-MM-DD>-onboarding-insight.md` with `source: inferred` and `derived_from: [<cited story-note ids>]` (per [`_provenance.md`](../../schemas/_provenance.md)). Below the threshold, the agent writes no insight note and the closing line is the invitation alone.
- **The insight is about the user's pattern, not about a recurring person.** Person co-occurrence belongs in the person file. The insight note's body talks about the user.
- **No-echo rule.** If the user named the pattern themselves inside a response, the agent either elevates it with citations across multiple stories or picks a different pattern. Never echo the user's own words back as discovery.
- **Onboarding stays soft.** Confrontation phrasing is disallowed even if data would support it — the user has had no chance to grant `permission-confront-*` yet.
- **Insight body language tracks the interview language; slugs and wiki-link IDs stay English** per `PERSONAOS.md §8`.
- **Frontmatter in English. Body in the user's language of choice.** Wiki-link IDs are always English slugs, even inside non-English prose.
- **If the user aborts mid-Phase-4 (interview), nothing is in the vault except `init vault`.** Tell them so. Re-running `onboard` on an already-onboarded vault exits gracefully (Step 1a gating clause).
- **If the user aborts during §5h (some files written), keep what's written.** Do not roll back. The recap in §6 reports actual disk state.
- **Empty profile sections are fine.** `# Identity` / `# Biases` / `# Skills` may stay empty if the corresponding interview facets were skipped or produced no extractable content. The `chat` skill fills these ambient as facts surface in subsequent conversations.
