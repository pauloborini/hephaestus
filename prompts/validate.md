# Validate

## Purpose

Check whether the package meets the kit's minimum contract. A parameterized phase with **one body, two targets**: `verify(staging)` proves intent (phase 10) and `verify(applied)` proves the result (phase 12).

## Inputs

- parameter `Target: staging` | `Target: applied` (one body, two targets — do not split the file);
- in `staging`: `.hephaestus/staging/` + schemas/manifests;
- in `applied`: worktree + `.hephaestus/staging-manifest.json` (+ `staging-deletions.json`).

## Outputs

- verdict `staging` | `applied` (parameterized by `Target`);
- defect findings appended to `.hephaestus/manifests/findings.json` when a failing gate evidences a defect.

## Target

- `Target: staging` — checks run against `.hephaestus/staging/` (the package materialized by `compose`, not yet written);
- `Target: applied` — checks run against the repository, plus the hash check: each artifact in `.hephaestus/staging-manifest.json` has sha256 recomputed on disk; divergence triggers rollback limited to the transaction paths, per the baseline and the recovery rule in `prompts/apply.md`. On success of every required gate and with no blocking adoption pending, compare `stateWrite` and record `meta.adoptionStatus: validated` on the state without replacing `answers`, updating the receipt; on failure, keep the state and treat `applied` as incomplete adoption on the next resume.

## Checklist

- `AGENTS.md` exists;
- `CLAUDE.md` exists at the root containing exactly the line `@AGENTS.md`, with no own content (bridge, never a parallel contract);
- `AGENTS.md` starts with the project name and an explicit agent contract (format `<Project name> — agent contract`), with no generic header;
- `AGENTS.md` is centralizing and concise;
- `AGENTS.md` contains posture, stop, workflow, precedence, and routing, not domain rules;
- `AGENTS.md` has triage, type selection, scoped authorization and hard-boundary handling, pre-confirmation, and final validation;
- scoped authorization, premises, criterion, simplicity, surgical change, and invariants are inside workflow steps 2 and 3, not promoted to their own section;
- `AGENTS.md` does not repeat what `project-rules/rules/operational_rules.md` norms (gates, tests, baseline, closeout, commits);
- workflow, internal precedence, and base universal rules follow the template's fixed protocol, without drift;
- validation gates in `AGENTS.md` are filled with real stack tools (no `<fill in during synthesis>` placeholder);
- the repository-structure and documentation section references real `project-rules/` components (indexes, rules, references, contracts) and project docs;
- triage tries to read `project-rules/index/<type>.md` and blocks when the required index does not exist, without forcing context by inference;
- pre-confirmation is informative and uses the already-loaded index, without waiting for approval;
- generated categories have a clear operational role;
- needed rules are coherently distributed in `project-rules/`;
- mandatory rules were preserved in `project-rules/rules/*`;
- indexes in `project-rules/index/*` point only to existing rules and references;
- every file in `project-rules/{rules,reference,contracts}/` is triggered by at least one `project-rules/index/*.md` (no orphan rules, references, or contracts);
- rules and references in `project-rules/` cite only existing files inside `project-rules/`, canonical `_app-vault/` consultation files (`INDEX.md`, `docs/decisions/**`, `docs/TEMPLATES/**`, `specs/**`), or external dependencies recorded in the report;
- contracts in `project-rules/contracts/`, when present, are referenced as consult-only;
- reference fragments were preserved or omitted with justification;
- naming is neutral;
- there is no real-identity leak: the identity hygiene scan (`references/vault-schema/SCHEMA.md` §2.5) over every composed artifact (`AGENTS.md`, `project-rules/`, `_app-vault/`, and the `.app-work/` files this run created or rewrote) returns zero hits; hits in sources kept byte for byte are findings and pendings, not a failure of this gate;
- `.app-work/.gitignore` carries `references/`, `private/`, the text-only evidence block, and the public set when the repository-visibility answer (or the conservative default) requires it, and keeps every project line that existed before the run (reconciliation never removes a line); under a `versioned` answer, every public-set line already present is recorded as a closeout pending, never removed;
- no engine-managed pack (folder with `pack.json`) was relocated by the run, and no file inside an engine-managed folder (a folder with `pack.json` or `roadmap.json`, `references/vault-schema/SCHEMA.md` §2.2) was written;
- each derived entry has a `derivedFrom` matching a planned `move`/`delete`/`condense`, used `operation: amend`, changed only the reference it names, and landed inside `.app-work/`, outside every engine-managed folder and outside the project files of `issues/`;
- link delta: in every file the run wrote or moved, no relative link that resolved before the run is broken after it, and no link targets a path the run removed; a link already broken before the run is a finding, never a failure of this gate; links with a URL scheme (`scheme://`) and pure anchors are not checked;
- `AGENTS.md` carries the universal rules on personal data in versioned artifacts and on commit identity from the template;
- `project-rules/scripts/validate_project_rules.py` exists and is byte-for-byte identical to `templates/project-rules/scripts/validate_project_rules.py`;
- files follow the minimum schemas;
- the final tree does not depend on an empty file to look complete;
- external dependencies cited by `project-rules/` were recorded in `.hephaestus/manifests/external-references-report.json`, when they exist;
- `.hephaestus/manifests/external-references-report.json`, when present, satisfies `schemas/external-references-report.schema.json`;
- `.hephaestus/manifests/run-state.json` exists and correctly distinguishes `in_progress`, `produced`, `validated`, and `failed`;
- validate the checkpoint against `schemas/run-state.schema.json`. Older entries without `operation` remain readable. On `Target: applied`, require a one-to-one match between `staging-deletions.json` paths, the completed deletion receipts of this transaction and `artifactsWritten` entries with `operation: delete`. Check each path is absent on disk. Missing, repeated, unexpected or unproven deletions block validation before recording `validated`. Do not infer success from a legacy entry without an operation;
- for new kit issue rows, recheck the specific repair evidence against the target and the ID allocation against the original index under `references/vault-schema/SCHEMA.md` §2, Issues. A path change alone never proves a repair;
- remaining pendings, conflicts, and ambiguities are explicit.

## Writes to the repository

Yes — only on `Target: applied`, the only allowed write is merging the `meta.adoptionStatus: validated` marker into `.app-work/hephaestus-state.json`, preserving `answers` and the other blocks, and updating `stateWrite` on the run-state; on `Target: staging`, there is no versioned write. The package and its canonical artifacts are not altered.

## Possible statuses

- `valid`
- `degraded`
- `blocked`

## Rules

- use `degraded` when the package is useful but there are gaps or a controlled conflict;
- use `blocked` when essential structure is missing or there is a relevant risk;
- use `blocked` when the identity hygiene scan finds a hit in a composed artifact; the report names the path and the pattern class, never the matched value;
- never mask a serious conflict as a cosmetic observation;
- use `blocked` when `AGENTS.md` received rules that should live in `project-rules/rules/*`;
- use `blocked` when the triage and pre-confirmation workflow is missing;
- use `blocked` when `AGENTS.md` retains an obsolete fixed protocol (for example pre-v11 mandatory-stop blocks or missing hard-boundary, complete-code/no-escape-hatches, or commit-identity universal rules) or lacks the required `_app-vault/INDEX.md`, `.app-work/INDEX.md`, or `DECISION_PROTOCOL.md` anchors; never mark `meta.adoptionStatus: validated` or bump `meta.packVersion` to the current kit version when fixed-protocol drift in `AGENTS.md` remains unresolved;
- use `blocked` when `AGENTS.md` still contains a synthesis placeholder (`<fill in during synthesis...>`, `<preencher...>`, `<Project name>`, `<Nome do projeto>`) in the header, gates, or structure section;
- use `blocked` when any index lists a required rule or reference that does not exist;
- use `degraded` when relevant fragments lack a clear destination but the package is still operable;
- use `degraded` when there are legitimate external dependencies not yet internalized, even with a complete report;
- a location pointer (a path cited only as the place where an artifact lives) recorded as `valid` is not a dependency to internalize;
- use `blocked` when there are broken or unreported external dependencies;
- a failing gate that evidences a defect (package contract violation, blocked structure, hash divergence after recovery) is appended as a finding to `.hephaestus/manifests/findings.json` with `type`, normalized `path`, `statement`, `severity`, and `findingSignature = sha256(finding type + normalized path + normalized statement)` — the ledger is valid against `schemas/findings.schema.json`; the correction returns to the owning phase and the re-emitted `plan` carries the finding as the ISSUE-NNN operation (see `prompts/plan.md`); on `Target: applied`, recording the finding never replaces the rollback rule;
- use `blocked` when `run-state.json` prevents determining which phases are actually validated;
- never treat a `produced` phase as equivalent to `validated`;
- distinguish `failed` from `blocked` on the run-state: `failed` is a phase state that finished execution but could not be validated and is fully re-run on resume; `blocked` is a run state (not a phase) that indicates an impediment requiring a human decision and is not resumed on its own, per the resume rule in `prompts/preflight.md`;
- apply the single checkpoint rule from `SKILL.md` on both passes: every write to `.hephaestus/manifests/run-state.json` updates `lastUpdatedAt`; on starting `verify_staging` or `verify_applied`, mark the phase `in_progress`; when done, `produced` and then `validated` when every minimum check is consistent; a phase that ran and cannot be validated marks `failed` (full re-run on resume, per `prompts/preflight.md`);
- in `applied`, check `staging-manifest.json` against disk hash by hash (`checkAppliedHashes` gate); any divergence triggers rollback limited by the baseline and post-write hashes, without overwriting a concurrent change, and `.app-work/hephaestus-state.json` is never reverted;
- in `applied`, paths from `.hephaestus/staging-deletions.json` must not exist on disk after the transaction;
- on both passes, from the repository root run `python3 <this-skill-dir>/templates/project-rules/scripts/validate_project_rules.py --coverage-map .hephaestus/staging/.hephaestus/manifests/coverage-map.json` against the current run's `fragments.json`. This independent gate also runs for partial staging. Require one entry per fragment, no duplicates or unknown IDs. In applied verification use the same map from the approved staging, not an earlier run's ledger. Block on `invalid_coverage_map`. Record missing or legacy input skips and check the coverage obligation manually, including when Python is unavailable;
- run the governance validator as a required gate, including the vault domain, vocabulary and reverse-index checks. Record each legacy or missing-input skip and review that portion manually: in `staging`, `python3 <this-skill-dir>/templates/project-rules/scripts/validate_project_rules.py --root .hephaestus/staging` plus the project flags (`--extra-source`, `--allow-external`) of the `validate` gate, only when staging holds the whole package and every referenced existing project doc (otherwise record the skip and rely on `applied`); in `applied`, run the `validate` gate command of `project-rules/rules/operational_rules.md` from the repository root. Map each violation: `missing_*`, `invalid_*`, `unfilled_placeholder`, `obsolete_agents_protocol`, and `missing_governance_reference` ⇒ `blocked`; `external_governance_dependency` and `external_governance_pattern` ⇒ `degraded` when recorded in the external-references report, `blocked` otherwise; `not_reachable_from_index` and `unexpected_index` ⇒ `degraded`. Each violation is a finding. Without `python3` in the environment, record the skipped gate as an observation in the report; a skip never counts as a validation that ran;
- run `node scripts/validate-package.mjs <folder>` as a recommended gate before marking the phase `validated` — in `staging`, `<folder>` is `.hephaestus/staging`; in `applied`, it is the repository — conditional on the script being present in the install, with three distinct situations and a record of its own for each: (a) script present and `node` available (development checkout of the kit): run the gate; (b) target project environment without `node`: record the skipped gate as an observation in the report; (c) script absent from the install (`distributionMode: zip-release` — `packExcludes` excludes `scripts/` from the release zip): record the skip with reason "script not shipped in this install". A skip in (b) or (c) never blocks the phase as a failure, is never masked as a validation that ran, and never triggers guessing an alternate script path; skipping does not automatically change `validated` status;
- at the end, produce an objective closeout review with:
  - open pendings;
  - recommended decision for each relevant pending;
  - confirmation of `AGENTS.md` state;
  - confirmation of `project-rules/` state;
  - explicit summary of external references found and what should be internalized;
  - confirmation that a future resume can start after the last `validated` phase;
  - final conclusion: `ready`, `degraded-but-usable`, or `needs-followup`.
