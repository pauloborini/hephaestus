---
name: hephaestus
description: Use when the user asks for /hephaestus or to turn raw sources into project rules (AGENTS.md, project-rules, _app-vault, .app-work) in a single write transaction.
---

<!-- Language: **English** · [Português](SKILL.pt-BR.md) -->

# Hephaestus

> Greek name in the `greek-stack` umbrella.

## Purpose

This kit turns a user's raw sources into a fragmented, canonical, repository-native package of project rules, written in a single write transaction.

Follow this pipeline:

1. `preflight`
2. `discover`
3. `snapshot`
4. `fragment`
5. `route`
6. `reconcile`
7. `interview`
8. `plan`
9. `compose`
10. `verify_staging`
11. `apply`
12. `verify_applied`
13. `closeout`

## Surface

Single command: `/hephaestus`. No mandatory subcommand.

One run governs the **four documentary territories** of the repository in a single write transaction (the `apply` phase):

| Territory | What lives there |
|-----------|------------------|
| `AGENTS.md` | agent posture, hard stop, workflow, precedence, and routing |
| `project-rules/` | operational project rules |
| `_app-vault/` | product decisions (`DEC-NNN`) and specs |
| `.app-work/` | process: state, issues, guides — never a rule input |

Two internal modes, decided by the adoption state in `.app-work/hephaestus-state.json`:

- `adopt` — state absent or adoption not yet validated: **full adoption** of the four territories into the canonical package. Scaffolding folders or “keep”ing content already under a vault root is not enough: product rules found (including under `.app-vault/` / `_app-vault/` outside `docs/decisions/`, `### D\d+` headings, `DECISIONS_*`, “Closed decisions” sections, ADRs/specs with observable norms) **become `### DEC-NNN` in `_app-vault/docs/decisions/`** in the same run; vault paths outside the closed list in `references/vault-schema/SCHEMA.md` §2 are recategorized (process → `.app-work/`, spec → `specs/`, decision → `docs/decisions/`); `INDEX.md` is derived from materialized `Affects:` fields. Empty `docs/decisions/` scaffold while decision material still lives outside the canonical form = incomplete adoption — closeout `needs-followup`, never `ready`;
- `maintain` — only state present with `meta.adoptionStatus: validated`: reduced scope. Missing, legacy, or `pending`/`applied` adoption remains in `adopt` to complete and validate adoption. In `maintain`, inventories drift and other tools' artifacts (`catalog/drift-catalog.json`) **and** the interior of `.app-work/` (F/STALE packs, loose `.md`, `private/references/`, legacy `done/`, flat archive, duplicates, paths outside the closed list). Non-touch (INV2) applies only to paths **already** on the §2 closed list in canonical form — being under the vault root does **not** imply canonical. Process territory (INV9): only `keep|relocate|delete|condense`. Live schema includes `roadmap/`, `docs/`, `guides/legados/`. A new pattern → `includeInPack` interview → `.hephaestus/pack-candidates.json`; the state overlay does not invent folders; a run never edits the installed skill. The kit does not depend on an auxiliary organization skill.

Every run follows the 13-phase pipeline above, with controlled returns through `prompts/interview.md`. Reconciliation awaiting answers remains `produced` and cannot release planning or application. Passing through the interview with no new questions does not consume a batch.

## Framework agnosticism

The kit is framework- and language-agnostic.

- The generated structure (`AGENTS.md` + `project-rules/`) is the same for every repository.
- Templates do not prescribe framework-specific tools, commands, or gates.
- During composition, detect the target repository's framework and language (for example Flutter, React, Go, or Python) and fill rules, checklists, and gates with its real tooling (analyzer, linter, structural validator, test command).
- User-specific domain rules belong in the generated package, never in this kit.

## Kit language

English is the canonical language of this kit (**DEC-007**): `SKILL.md`, phase prompts, references, templates, schemas, catalogs, and maintainer docs without a locale suffix are English-only canonical. Execute from this file, never from `SKILL.pt-BR.md`. The parallel `*.pt-BR.md` pairs (`SKILL.pt-BR.md`, `README.pt-BR.md`, `COMMANDS.pt-BR.md`, `RELEASE.pt-BR.md`) are informational translations only. On procedural divergence, English wins. There is no `SKILL.en.md`. Vault/AGENTS protocol tokens in `templates/` and SCHEMA (`Affects:`, `### DEC-NNN`) stay as identifiers — they are not a `*.pt-BR.md` pair. Fill project-facing language from the target repository.

## Execution state

Before any write under `.hephaestus/`, including the first checkpoint or an interruption mark, apply the private storage check in [preflight](prompts/preflight.md#private-storage). Stop without writing if it fails. This also applies on resume, before saving temporary answers and before backing up files. The versioned project state follows its own protocol below.

For multi-step work, keep a checkpoint at `.hephaestus/manifests/run-state.json` in the user's workspace.

That file is required whenever work spans multiple phases, so a run can resume after interruption. It is process machinery, not part of the generated canonical structure. The `.hephaestus/` directory is fully ephemeral and gitignored: staging, backup, run-state and execution ledgers live there, and `apply` ensures the target `.gitignore` retains the directory exclusion. That later write cannot protect earlier phases.

## Project state

Besides the ephemeral checkpoint, execution reads and writes the project's **versioned** state at `.app-work/hephaestus-state.json` (lowercase name — the validator gate rejects uppercase variants). It is hand-editable and split into **four blocks** (D29), each with a distinct reading owner:

| Block | Read by | Content |
|-------|---------|---------|
| `meta` | `preflight`, `apply`, `verify(applied)` | `packVersion`, `schemaVersion`, `lastRunAt`, `lastRunId`, and `adoptionStatus` (`pending`/`applied`/`validated`) — versions, identity, and adoption cycle |
| `routing` | `preflight` and `route` | catalog overlay (same shape as `catalog/routing-defaults.json`) plus optional `forbiddenPatterns` — overlay does not invent folders |
| `answers` | `route` (cascade level 2) and `interview` | map `questionKey` → persistent human answer with structured `answer`, `scope` (`this-project`/`promote-to-catalog`), `contextFingerprint`, and `sourceEvidence`; `this-run` answers live in `.hephaestus/manifests/run-answers.json` |
| `shield` | `route` (before level 1) and `compose` | opt-in shielding of third-party content: list of `{ path, selector }`, empty by default |

The file carries **no metrics**: telemetry (for example `llmDecidedRatio`) lives in `.hephaestus/`, never here — a file that accumulates telemetry stops being hand-editable in practice. Unknown top-level fields are **ignored** and the needed information is asked again, never migrated (D4). `interview` writes answers and may mark adoption as `pending` outside the transaction; `apply` marks `meta.adoptionStatus: applied` before touching the package; `verify(applied)` marks `validated` only after every adoption gate. Those merges preserve the other blocks and update the `stateWrite` receipt for safe resumption. Rollback never reverts human answers (INV1, exception declared in `prompts/apply.md`).

## Core rule

Do not invent the final tree freely.

Before producing any final artifact:

- read this `SKILL.md`;
- read only the prompt for the current phase in `prompts/`;
- use `templates/` as the structural target;
- use `schemas/` to constrain output shape;
- use `references/` (plural) only as kit support; do not confuse it with the generated package's `project-rules/reference/` directory;
- per-phase anti-invention matrix: [references/anti-invention-gates.md](references/anti-invention-gates.md) (DEC / path / folder / text — do not dump the matrix into this SKILL);
- use `manifests/` for names, policy, and metadata.

## Target structure

The final package follows this canonical structure:

```text
AGENTS.md
CLAUDE.md            (one-line bridge: `@AGENTS.md`)
project-rules/
  index/
  rules/
  reference/
  contracts/       (optional)
  scripts/
    validate_project_rules.py   (kit-maintained governance validator)
.hephaestus/         (process checkpoint; optional in the final package)
  manifests/
```

Optional categories may be omitted when source material is insufficient. `AGENTS.md` is mandatory.

`project-rules/scripts/validate_project_rules.py` is the governance validator: a byte-for-byte copy of `templates/project-rules/scripts/validate_project_rules.py`, installed and refreshed by every run (`prompts/compose.md` §Governance validator) and run as the `validate` gate. It checks the root contract (including the current `AGENTS.md` fixed protocol, anchors, and absence of synthesis placeholders), the indexes against the `AGENTS.md` triage table, broken references, Markdown governance dependencies outside `project-rules/` (allowing canonical `_app-vault/` consultation, existing project docs from `AGENTS.md`, and explicitly declared `--allow-external` location pointers), and files no index reaches. Project-specific needs go through its flags, never through edits to the copy.

`CLAUDE.md` is a bridge, never content: one `@AGENTS.md` line and nothing else. It exists so clients that only read `CLAUDE.md` land on the same contract without maintaining two files. If the project already has a `CLAUDE.md` with its own content, reabsorb that content into `AGENTS.md`/`project-rules/` and reduce the file to the bridge — never leave two live contracts.

## Fragment contract

Assign each raw-source fragment an operational role:

- `index` — task routing, reading order, context triggers;
- `rules` — mandatory, recurring, or normative behavior;
- `reference` — examples, tables, long contracts, supporting material;
- `manifest` — provenance, coverage, conflict, or validation metadata.

There is no canonical `memory` role. Persistent agent preferences belong to the client memory system, not to the generated package.

If the role assignment is weak, mark it `unknown` or low confidence, record the ambiguity, and do not force an arbitrary category.

## Phases (Progressive Disclosure)

**Load rule:** at each step, read **only** the current phase prompt in `prompts/` (+ schemas/refs listed on the row). Do not preload the other `prompts/*.md`. I/O, gates, and procedure live in the prompt — this index does not duplicate them.

`prompts/validate.md` is **one body, two targets** (`Target: staging` = phase 10 `verify_staging`; `Target: applied` = phase 12 `verify_applied`). Keep both targets in the same file.

| # | Phase | Prompt | Job | Reads (min.) | Produces (min.) |
|---|-------|--------|-----|--------------|-----------------|
| 1 | `preflight` | [prompts/preflight.md](prompts/preflight.md) | Gate git/worktree + resolve `mode` | `catalog/*`, state if present | `run-state.mode` |
| 2 | `discover` | [prompts/discover.md](prompts/discover.md) | Source inventory by mode | naming-policy, drift-catalog | inventory / missing |
| 3 | `snapshot` | [prompts/snapshot.md](prompts/snapshot.md) | Freeze sources byte-for-byte | discover inventory | `snapshot.json` |
| 4 | `fragment` | [prompts/fragment.md](prompts/fragment.md) | Cut units with provenance | snapshot | `fragments.json` |
| 5 | `route` | [prompts/route.md](prompts/route.md) | Territory/regime cascade + evidence | fragments, catalog, state | `routing.json`, queue |
| 6 | `reconcile` | [prompts/reconcile.md](prompts/reconcile.md) | `DEC-NNN` identity (match/mint) | routing, `docs/decisions/**` | `identity-map.json` |
| 7 | `interview` | [prompts/interview.md](prompts/interview.md) | Drain queue; writes state outside tx | queue, `answers` block | state `answers` |
| 8 | `plan` | [prompts/plan.md](prompts/plan.md) | Readable plan + destructiveness | execution ledgers | `plan.json` / `plan.md` |
| 9 | `compose` | [prompts/compose.md](prompts/compose.md) | Materialize staging (no repo writes) | templates/, references/ | `staging/**` + manifest |
| 10 | `verify_staging` | [prompts/validate.md](prompts/validate.md) `Target: staging` | Package contract on staging | schemas/, manifests/ | staging verdict |
| 11 | `apply` | [prompts/apply.md](prompts/apply.md) | Sole repo write (tx + backup) | approved staging-manifest | package on worktree |
| 12 | `verify_applied` | [prompts/validate.md](prompts/validate.md) `Target: applied` | On-disk hash; rollback if diverge | staging-manifest | applied verdict |
| 13 | `closeout` | [prompts/closeout.md](prompts/closeout.md) | Report/verdict; does not alter package | templates/, manifests | `report.md` |

Modes `adopt` / `maintain` are **not** phases — see Surface.

## Guardrails

- Do not cite real projects in distributable artifacts.
- Versioned content hygiene (`references/vault-schema/SCHEMA.md` §2.5): no real personal data, token, key, or home path in any artifact the kit composes; evidence is text-only; the kit reports Git history exposure and never rewrites history or Git config.
- Do not copy long examples without neutralization.
- Do not create categories with no operational role or empty files merely to look complete.
- Do not mark output `valid` when minimum contracts fail.
- Keep `AGENTS.md` concise and centralizing. Domain, architecture, UI, contract, security, and operational rules belong in `project-rules/rules/*`.
- Engineering rules must be self-contained: nothing in `AGENTS.md` or `project-rules/` may depend on an external file to complete a decision. Consulting product DECs and the local vault protocol is allowed without duplicating values.
- Map and report, never hide, external dependencies cited from `project-rules/`.
- Nothing is written to the repository outside the explicitly delimited writes: `interview` writes answers/`pending` outside the transaction, `apply` materializes the package and marks `applied`, and `verify(applied)` marks only `validated`.
- Never treat `in_progress` as complete after interruption, nor `produced` as equivalent to `validated`.
- Do not conclude composition without a fragment-to-destination coverage map.
- Do not close work without listing pending items or confirming that none remain.
- The distributable package's final exclusion list lives in `manifests/kit-manifest.json:packExcludes`; no content exclusion is hard-coded in scripts.

## When to block

Block completion when `AGENTS.md` is missing; role assignment is mostly ambiguous; the final package depends excessively on weak inference; real identity leaks (identity hygiene scan hit in a composed artifact, `references/vault-schema/SCHEMA.md` §2.5); execution state is corrupted enough to prevent safe resumption; minimum schema contracts fail; the worktree has an unproven delta from this run or the backup is incomplete in the `apply` phase; or, in `adopt`, decision sources existed and `docs/decisions/` remains scaffold-only / without matching `### DEC-NNN` in the identity map.

## Mandatory closeout

At completion, always state pending work; recommend a resolution for relevant ambiguity or conflict; confirm that `AGENTS.md` is centralized and not a rules dump; confirm `project-rules/` contains the needed rules; report external references in `.hephaestus/manifests/external-references-report.json`; verify the `run-state.json` phase states; verify coverage-map destinations; and state whether the package is usable.
