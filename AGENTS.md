# AGENTS.md — Caelum Argenteum

Documentation version: **5.18.110a** - 2026-12-24.

Startup guide for AI agents and human contributors. This file describes **how
to work** on the project, not what balance or design it contains. Balance
values, recipes, and design decisions live in the canonical documents in
`docs/` and in the author's decisions.

## What this project is

- **Caelum Argenteum** is an independent dark-fantasy FPS-RPG inspired by
  nineteenth-century Argentina, built on GZDoom/ZScript.
- **Author and designer:** Damián Curti.
- **Target engine:** GZDoom 4.14.2 (Windows 11).
- **Current documentation version:** declared in this file's opening header.
- **Status:** the final product must be independent of Doom assets.

## Repository structure

| Path | Contents |
| --- | --- |
| `src/` | Everything packaged into the PK3: maps (`maps/`), ZScript code (`caelum/`, `impactphysics/`, `crafting/`), sprites, models, fonts, sounds, music, graphics, and license notices. |
| `docs/` | Canonical documentation: `PROJECT.md`, `SYSTEMS.md`, `MAP01.txt`, `ASSETS.md`, `HISTORY.md`, `SPRITE_ART_DIRECTION.md`; working documents `CONTEXT.md` and `TASKS.md`; engineering guides `GZDOOM_DEVELOPMENT.md` and `KNOWN_PITFALLS.md`; generated `DOCUMENT_INDEX.md`. |
| `assets/` | Art and audio sources, climate data, first-person views, optional generators (`generators/`), manifests, and validation records. Not packaged at runtime. |
| `build/` | Regenerable PK3 (`caelum_argenteum_dev.pk3`), rebuilt with `build_dev.ps1`. |
| `archive/` | Known backups of previous versions, kept for recovery. |
| Root | `README.md`, `build_dev.ps1`, `run_dev.bat`, `validate_project.py`, `build_document_index.py`. |

Only `src/` goes into `build/caelum_argenteum_dev.pk3`. `assets/generators/`
are optional editing utilities; their outputs are already in `src/`.

## Which document to read per task

| Task | Reference document(s) |
| --- | --- |
| Understand the project, premises, roadmap, status, and current validation | `docs/PROJECT.md` |
| Game rules: controls, combat, crafting, economy, Box, survival, dialogue | `docs/SYSTEMS.md` |
| Story, canon, MAP01 specification, and implementation boundaries | `docs/MAP01.txt` |
| Suno effects, single-master workflow, audio, art, attributions and generators | `docs/ASSETS.md` |
| 3D modeling, realistic surfaces, rigs, sprite fallbacks and visual review | `docs/SPRITE_ART_DIRECTION.md` |
| History of decisions and previous documents | `docs/HISTORY.md` |
| Installation, build, and summarized status | `README.md` |
| Quick summary before reading the rest | `docs/CONTEXT.md` |
| Active tasks and acceptance criteria | `docs/TASKS.md` |
| Engineering orientation, build/launch and reusable patterns | `docs/GZDOOM_DEVELOPMENT.md` |
| Verified lessons and unresolved defects | `docs/KNOWN_PITFALLS.md` |
| Locate sections in long docs (over 5,000 words) | `docs/DOCUMENT_INDEX.md` |
| Locate an NPC's dialogue or bilingual/shared UI text | `src/dialogues/INDEX.md`, `src/localization/INDEX.md` |

Dialogue sources are owned by NPC/shared files under `src/dialogues/`; its
`index.json` is authoritative for assembly and node order. Edit those sources,
not `runtime.usdf` or the root compatibility alias `CAPALOMO`. After editing
dialogue or `src/LANGUAGE`, run `python build_dialogue_index.py build`.
Use its `npc`, `find` and `read` commands for bounded reads; they check freshness.
Project validation and packaging also reject stale runtime/localization indexes.

## Production instructions for agents (#1123)

- Before changing models, materials, animations or creator previews, read
  [the 3D review checklist](docs/SPRITE_ART_DIRECTION.md#approved-3d-reference-checks)
  and the current 3D art direction immediately below it. Inspect the active
  MODELDEF and runtime overrides. Compare the assembled model in motion
  with the approved player, cast or regional reference. A flat texture
  preview alone cannot establish eye relief, a grip or costume fit.
- For author-requested Suno enemy effects, follow
  [the prompt and download procedure](docs/ASSETS.md#suno-enemy-effects).
  Check the actor's real events first. Keep Sounds prompts within 500
  characters. Extend one selected take at a time, join the selected chain
  in Suno and download one verified WAV per enemy. Cut variants locally.
  Generation and download credits have separate budgets. Respect the
  authorized scope and check existing masters before spending either.
- Preserve provenance, gameplay timing and approved identities. Report
  what was checked in files, what ran in GZDoom and what the author
  actually saw or heard separately.

## Conventions

- Code, identifiers, and the general README are **in English**.
- All maintained documentation is **in English**. Explanatory comments in
  gameplay code remain in Spanish; help, diagnostics, comments and docstrings
  in tooling modified under issue #6 use English. Game localization remains bilingual.
- Textual documentation sources use UTF-8.
- Preserve provenance and attribution for owned and external resources.

## Permanent premises

Premises 1 to 10 come from `docs/PROJECT.md`, section "Permanent premises".
Premises 11 to 20 were added on request by the author.

1. Code, identifiers, README, and all documentation in English. Explanatory
   comments inside code remain in Spanish, so the author and Spanish-speaking
   collaborators understand the intent of each block. Modified tooling uses
   English comments, docstrings, help and diagnostics.
2. Prefer stable native GZDoom 4.14.2 functions. Keep a single authoritative
   source for data and a shared architecture between weapons and actors.
3. The final product must be independent: do not distribute Doom assets.
   Preserve provenance, attribution, and modifications for owned or external
   resources. Development dependencies do not equal authorization to distribute.
4. Do not invent balance values, recipes, story, or pending decisions. The
   author's design and later corrections set those data.
5. Protect what is already accepted and validate only what a revision affects.
   Distinguish static analysis, an isolated engine test, and author acceptance.
6. GitHub is the primary working source: one issue defines one patch, implemented
   on a focused branch and delivered through a linked PR. Several focused commits
   may implement that issue. ZIPs are optional exports, not the source of truth.
   Do not distribute development IWADs, executables or test fixtures.
7. **Consolidated documentation updated in every patch.** `README.md` is the
   general entry point and is reviewed with each delivery. Keep these five
   `docs/` files; integrate new topics into their chapters before creating
   another file. A new permanent document is justified only if the author
   requires it.
8. Every delivery updates version, real status, decisions, next steps, and test
   results in the same change. Use MAJOR.MINOR.PATCH releases with an optional
   lowercase letter for author-requested documentation/hotfix patches:
   4.36.0i -> 4.36.1 -> 4.36.1b -> 4.36.2 -> 4.36.3. Intermediate commits and later
   acceptance of the same patch do not increment its version. Keep historical
   labels unchanged. The larger-version roadmap remains in force. Do not duplicate
   state between a per-patch README and thematic reports. Keep temporary export
   instructions out of current installation guidance; preserve older ones in history.
9. Preserve history and unique content. Before retiring a document, integrate
   its current information and preserve the original. Do not silently delete
   local files or keep obsolete requirements as current instructions.
10. **Folders with a clear responsibility.** Before removing files, check
    consumers and provenance. Keep useful sources in assets, package only src,
    and back up known retirements. Keep outstanding author tests in the single
    root `pending_test.txt`, with confirmed results in `docs/HISTORY.md`.
    V5.0 reorganizes code through small changes
    with save compatibility.
11. Every change must be traceable to an issue or task.
12. No agent deletes files without explicit authorization.
13. Generators must be deterministic (same input, same byte-for-byte output).
14. One model per task. Routine tasks → economical model (DeepSeek).
    Architecture, narrative, or complex review → advanced model
    (ChatGPT Pro). Document in AGENTS.md which model is expected for each
    task type.
15. Saves always migratable. No change may invalidate an existing save
    without explicit, tested, and reversible migration. Schema changes
    carry a revision number and idempotent migration logic.
16. Data outside logic. Balance values, recipes, coordinates, names, and
    texts live in data or documents, never hardcoded in logic. If an agent
    needs a number that is not in the documents, it must ask, not invent it.
17. One change, one reason. Each commit or PR addresses a single purpose.
    Visual changes, balance changes, and code changes are not mixed, so
    that only what failed can be reverted.
18. Cross-verification between AIs. When possible, one AI reviews another's
    work. DeepSeek reviews ChatGPT's code; ChatGPT reviews DeepSeek's
    design. Reduces errors without the author having to review every line.
19. Documentation is the contract. If code and documentation differ, the
    documentation prevails until updated. An agent that finds a discrepancy
    must report it, not silently "fix" the code to match.
20. Issues are the unit of work. Every significant change (code, balance,
    document, map) originates in an issue describing the problem or
    objective, reference documents, explicit scope, and acceptance criteria.
    A PR without a linked issue is not reviewed.

## Expected workflow

### Standing performance policy (#128)

The author requires accepted performance improvements to be integrated into
normal gameplay and activated automatically when the entire map contains at
least 500 living combatants, including offscreen bodies. Keep the threshold
definition in SYSTEMS and its shared runtime constant authoritative. Isolated
diagnostic prototypes remain useful evidence; they are not a completed
production delivery. Apply each optimization to the subsystem it supports;
do not invent faction, civilian, targeting or combat rules for unrelated AI.
Retain individual combat/resources/collision unless the author explicitly
changes that policy. Native visual tests run unpaused in the background with `-nosound` from startup.
For a test that requires audio, set the master volume to at most 5% before the engine starts;
temporary keep-awake requests must be released afterward.

On 2026-10-17, under #318, the author rejected the 6,000-simultaneous-attacker
scale for the game and instructed that it never be tested again. Do not rerun
the retired 6,000-attacker city or 6,000/1,000 flat stress cases. Preserve their
historical evidence without treating old reproduction scripts as authorization.
Current approved comparisons use peaceful scenes and 1,000 attackers against
600 defenders. This is a diagnostic scope, not an invented production army cap.

The author made performance a standing engineering priority on 2026-10-17
(#318). Apply the measurement and large-map lessons in
`docs/KNOWN_PITFALLS.md` (CA-KP-110 through CA-KP-115) to affected work. Report
frame presentation and frame-time tails as well as simulation throughput;
35 tics/s alone cannot establish playable rendering. Preserve representative
mansion/sewer references and city/ground-facing/siege scenarios. The author's
60-FPS expectation for mansion/sewers is measured on a recorded environment,
not assumed from map size or a successful build. Verify suspected costs before
removing gameplay or visual features; diagnostic ablations are not production
acceptance. Document new reusable performance findings in KNOWN_PITFALLS.

On 2026-10-17 (#318), the author prohibited routine global actor scans as an
implementation default. Prefer local spatial queries, event-maintained typed
registries and shared results. Do not scan every possible actor per tic, NPC,
emitter or recipient. Exceptions are narrow: document the correctness need,
trigger/frequency, population bound, ownership and measured worst-case cost.
Initialization, save migration and shared censuses are candidates for justified
exceptions, not automatic exemptions. Review existing scans in affected code;
preserve required offscreen behavior and the authoritative >=500 census rule.
Hiding actors from the renderer does not authorize ignoring their gameplay.

### Patch workflow

1. **Read context.** Start with `docs/CONTEXT.md`, then the canonical document
   for the task per the table above, using selective reading to open only the
   relevant sections.
2. **Review impact.** Check whether the change affects already-accepted
   systems; do not reopen what was approved without reason and do not invent
   pending values.
3. **Make minimal changes.** Modify only what is necessary and only new or
   affected files.
4. **Update documentation.** Reflect version, status, decisions, and test
   results in the same change.
5. **Report tests.** Separate static analysis, an isolated engine test, and
   author acceptance; state what remains pending.

6. **Review and acceptance.** Planning and a concrete issue happen in Work;
   desktop Codex implements the issue and runs relevant tests. Review the linked
   PR and test evidence, then obtain author acceptance where required. A merged
   PR or closed issue does not confirm a manual test.
   The author requested branch consolidation on 2026-10-17 (#328): keep only
   main after integrating completed work. Preserve branch-tip ancestry and
   local changes; detach retained auxiliary worktrees instead of deleting files.

## Selective file reading

Prefer targeted reads over whole-file or whole-repository dumps. These rules
reduce unnecessary context consumption; they are workflow instructions, not
technical access controls, and they do not promise a measured token or quota
saving. Files present on disk do not consume context until their contents are
read or a large tool output is returned.

1. Read applicable agent instructions, the brief project context and the
   current issue first. Use the task/document mapping to select only the
   relevant sources.
2. Before opening a large file, search filenames, symbols, terms or indexed
   headings. Prefer `rg --files` for file discovery and `rg -n` for scoped
   text searches when available.
3. Read the relevant functions, sections or line ranges with enough
   surrounding context to understand them. Expand to callers, shared rules,
   initialization, persistence or other dependencies when correctness
   requires it. Whole-file reads remain appropriate for short files or
   genuinely broad changes.
4. Use `docs/DOCUMENT_INDEX.md` as a locator, not as a reason to load every
   indexed document. Preserve the existing hash/freshness and regeneration
   requirements; never rely silently on stale line ranges.
5. Scope initial searches to likely source directories. Avoid recursive dumps
   of the whole repository, full documentation, historical archives, binary
   assets or accumulated QA output without a concrete task-related reason.
   Expand searches when initial results are insufficient.
6. Treat `build/` as generated packages and local test evidence. Read only
   the current task's logs, captures and reports, or older evidence directly
   relevant to a reproduced failure. Begin with a targeted filename search or
   bounded listing, then relevant excerpts. Inspect full logs or images when
   necessary to understand the result; never hide unresolved errors through
   output truncation.
7. During PR review, start with the diff and submitted test evidence, then
   inspect affected dependencies. Reuse evidence only when it applies to the
   final changes and tested build. Repeat tests for changed behavior,
   unresolved risks or required validation gates.
8. Reuse already-read information within a session while it remains current.
   Reread after relevant changes or when needed content is missing. Keep tool
   output bounded and focused; report concise evidence without dumping large
   logs.

See the search and range-reading examples in
`docs/GZDOOM_DEVELOPMENT.md`; this list remains the single authoritative
policy.

## Current-version convention

README declares `Current release:`. AGENTS and all eight versioned documents in `docs/`
declare `Documentation version:` within their opening 1,000 characters, with
optional Markdown bold formatting. All current markers must agree and use
MAJOR.MINOR.PATCH with an optional lowercase letter for author-requested
documentation/hotfix patches. Ancillary guides, templates, the generated
`DOCUMENT_INDEX.md` and pending tests without a current-version header inherit
README's release; versions in their provenance or individual test entries
identify the original release. Historical labels and original archived
snapshots remain evidence, not current instructions.

## Engineering guides and document index

- [docs/GZDOOM_DEVELOPMENT.md](docs/GZDOOM_DEVELOPMENT.md) gives technical
  orientation: navigation, Windows build/launch, reusable patterns, evidence
  levels and minimal test selection. [docs/KNOWN_PITFALLS.md](docs/KNOWN_PITFALLS.md)
  keeps stable CA-KP lessons with the required evidence labels and template.
- Consult the relevant guide sections for engineering tasks; do not require
  every task to read both guides in full. Update a reusable lesson in the same
  patch that establishes it, following the maintenance rules in each guide.
- [docs/DOCUMENT_INDEX.md](docs/DOCUMENT_INDEX.md) is a generated locator for
  maintained docs with strictly more than 5,000 words. For qualifying
  documents, search the index first and read only the relevant source ranges
  and necessary dependencies; small documents may be read directly. Regenerate
  with `python build_document_index.py` after an indexed source changes, is
  renamed or crosses the threshold. Stale line numbers must never be used
  silently: check hashes and regenerate before extraction, or fail clearly.
- These three files are ancillary/generated. They inherit README's current
  release and do not carry duplicate current-version headers. The validator
  checks their existence, readability, links and index freshness read-only.

## Pending author tests

The single [pending_test.txt](pending_test.txt) contains only actionable,
outstanding author checks. Each entry supplies a stable ID, originating version
and issue (or identifies a legacy release with no recorded issue), prerequisites,
reproducible steps and expected results. Carry outstanding entries forward.

Only explicit author confirmation of a passed test permits removing its entry.
In the same update, record the ID, originating version/issue, result, confirmation
date and qualifications in that release's [history entry](docs/HISTORY.md).
Failed, partial and unconfirmed checks stay pending. This author-approved
lifecycle permits removing confirmed entries, not deleting unrelated files.
When there are no pending tests, keep the tracked file empty; no boilerplate.
Agent-only checks and development backlog belong in PR evidence and TASKS,
respectively, rather than the author queue.
