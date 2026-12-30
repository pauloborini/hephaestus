# Preflight

## Purpose

Guard the ground before any work: require a git repository and a clean worktree, resolve deterministic mode and catalog, freeze the transaction baseline, and only then release later phases. This is phase 1 of 13 — no phase before `apply` writes canonical repository paths.

## Inputs

- user workspace (repository root);
- kit `catalog/routing-defaults.json` and `catalog/drift-catalog.json` (base catalog);
- `.app-work/hephaestus-state.json`, when present: `meta.adoptionStatus`, `routing` overlay, `shield`, and `answers` are consumed in later phases.

## Private storage

Run this read-only check from the repository root before the first write, on every resume and before each batch of ephemeral writes. Check the intended destinations before creating them.

1. Confirm `git rev-parse --is-inside-work-tree` prints `true`. Reject a symlink at the storage root or on the path to any output.
2. Require `git ls-files -- .hephaestus` to succeed with empty output. An ignore rule cannot protect tracked files.
3. Require `git check-ignore -q -- .hephaestus/` and a separate `git check-ignore -q -- "<path>"` for **each** target to exit zero. This includes `.hephaestus/manifests/run-state.json`, temporary answers and each backup. A single successful match in a list cannot prove coverage of the other paths.
4. On any failure, stop before writing, even a blocked checkpoint. Tell the user which protection is missing. The repository needs an effective `.hephaestus/` exclusion, no tracked files in that directory and a clean worktree. Never change Git configuration, the index or a canonical file to bypass this check. Once protected, repeat preflight and resume the same run when its receipts still match.

## Mode resolution

- `.app-work/hephaestus-state.json` **absent** ⇒ `mode: adopt`;
- state present with `meta.adoptionStatus: validated` ⇒ `mode: maintain`;
- state present without `meta.adoptionStatus`, or with `pending`/`applied` ⇒ `mode: adopt`: saved answers do not prove completed adoption;
- resolve by state presence **and** its explicit adoption evidence, never by heuristics over present structure: `_app-vault/`, `project-rules/`, or a generated `AGENTS.md` are not proof of a prior run (D3);
- unknown or missing `adoptionStatus` in a legacy state is treated conservatively as `pending`, with no silent migration;
- write the resolved `mode` to the `mode` field of `.hephaestus/manifests/run-state.json`, read by the next phase (`discover`).

## Gate

- private storage check passed before writing the mode or marking an interrupted checkpoint;
- a new run requires a clean worktree in both modes, with no override. Resuming the same `runId` admits only deltas proven by `stateWrite` and existing transactional receipts; any unproven change blocks, also with no override. Use `git status --porcelain --untracked-files=all` so files under an untracked directory are not hidden. Ignore only this run's own ephemeral artifacts under `.hephaestus/`, never other files;
- state handoff between runs: distinguish the delta on `.app-work/hephaestus-state.json` authored by a **prior kit run** (proven by that run's `stateWrite` receipt and an `adoptionStatus` coherent with the recorded cycle) from a non-kit delta — it is legitimate residue of the declared INV1 exception, never garbage to clean. A new run (new `runId`) with the state changed by a prior run blocks **oriented**: list the delta and the expected action — the user commits or discards the versioned state; the kit never cleans, reverts, or overwrites the state on its own initiative (INV1). Once the user acts, the new run resolves `mode` from `meta.adoptionStatus` normally;
- on first entry, record `stateWrite: { exists, sha256 }` with the observed answers file (`sha256: null` when absent); on resume, compare with the previous receipt before any merge. Do not update the receipt with concurrent bytes to make them look authorized;
- `mode` resolved;
- commit identity (non-blocking, `references/vault-schema/SCHEMA.md` §2.5): read `git config user.email`; when it is not a Git host noreply address, record `identity: personal-commit-email` in `phaseStates.preflight.notes` without the value, for the closeout pending. Never change Git config;
- catalog resolved: pack base + overlay from the state's `routing` block, when present;
- baseline: freeze the initial HEAD revision in the preflight checkpoint; in `plan`, complete `.hephaestus/manifests/transaction-baseline.json` before composition, with every exact path of create, overwrite, move source/destination, and deletion. Each entry records `path`, `exists`, and `sha256` (`null` when absent), plus `runId` and `head` on the ledger. Revalidate worktree/revision before that capture; existing paths must match the initial HEAD or the frozen source. Never rebuild the baseline to absorb a concurrent delta. The answers state stays outside this baseline;
- resume: an interrupted prior `run-state.json` is marked `status: interrupted` (and `lastUpdatedAt` updated) before any subsequent read or continuation; reread the file after that mark; resume from the last `validated` phase, fully re-running a phase in `in_progress`, `produced`, or `failed` (`in_progress` is never treated as complete after interruption); if `revalidation` requires a return, start at `requiredFrom` and invalidate every downstream phase; when the blocker needs human intervention, mark the run `blocked` and stop until an explicit decision — a `blocked` run is not resumed on its own, and the originating phase is fully re-run on the next authorized resume.

## Blocks if

- outside a git repository — refuse, naming the condition;
- worktree with an unproven delta from the same run — refuse, listing the pending files, mutating nothing; saved answers alone do not authorize ignoring other deltas;
- new run with the unresolved state delta of a prior kit run — oriented refusal listing the delta and the expected action (commit or discard, by the user), mutating nothing;
- state with a field the schema does not know: ignore the field and re-ask what is needed, without migration (D4);
- inconsistent baseline or divergent hash on resume: block before writing the target. Absence is normal before `plan`, but blocks `apply`. On resume after a partial write, check receipts and recover this run's own delta before recomposing; never run a full `apply` over a partially applied transaction.

## Writes to the repository

No canonical paths. Only the checkpoint `.hephaestus/manifests/run-state.json` and the ephemeral baseline `.hephaestus/manifests/transaction-baseline.json` are written (both gitignored).

## Outputs

- resolved `mode` (`adopt`/`maintain`) on the run-state;
- resolved catalog (base + overlay);
- `stateWrite`, initial HEAD revision in `phaseStates.preflight.notes`, and a link to the transactional baseline to complete in `plan`, excluding `.app-work/hephaestus-state.json`;
- `.hephaestus/manifests/run-state.json` with `currentPhase=preflight`; on completion, `phaseStates.preflight.status=validated` and the single checkpoint rule from `SKILL.md` applied (every write updates `lastUpdatedAt`).
