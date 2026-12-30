<!-- Language: **English** · [Português](RELEASE.pt-BR.md) -->

# Hephaestus — release procedure

Maintainer runbook. Does not ship in the user zip (`packExcludes`). Product contract: `DEC-003`
in the maintainer-local `_app-vault/` (gitignored, never published).

## What the user gets

1. GitHub Release `vN` on the public repository.
2. Asset `hephaestus-N.zip`.
3. After unpacking into the skills folder: `skills/hephaestus/` (fixed root, overwrites).

The zip contains the skill, prompts, schemas, templates, catalog, references, LICENSE, the
validation scripts needed for `/hephaestus` to run standalone, and the command reference
(`COMMANDS.md` / `COMMANDS.pt-BR.md`). It does not contain `_app-vault/`, `.app-work/`,
`RELEASE*`, tests, or the publisher.

## Version source

| Piece | Value |
|---|---|
| Canonical | `manifests/kit-manifest.json` → `"version": "N"` |
| Tag | `vN` (annotated, on the `main` SHA) |
| Zip | `hephaestus-N.zip` (from `scripts/pack-release.mjs`) |
| Next | always `N+1` |

## Preflight

- [ ] Clean worktree.
- [ ] `develop` (or cut branch) holds the content to publish.
- [ ] `gh auth status` OK.
- [ ] Guards active: `git config core.hooksPath` is `.githooks` and `git config user.email` is the GitHub noreply address (see Repository guards).
- [ ] `kit-manifest.json` version is already this release's `N` (bump committed).
- [ ] `main` will hold the final SHA before the tag (merge/PR).

## Receive approved upstream changes

The order for kit changes is Atlas → Shared → this repository. After the Atlas gates and Shared parity pass, run from this repository:

```bash
node scripts/sync-from-shared.mjs --check
node scripts/sync-from-shared.mjs --apply
```

Review the resulting diff and update the public Portuguese documentation when the English change affects its pair. This handoff script only changes the working tree. It does not build the zip, commit, push, or publish. The release remains a separate operation performed directly here.

## Gates (required)

From the repository root:

```bash
node scripts/check-identity.mjs
node scripts/validate-skill-kit.mjs
node scripts/check-public-docs.mjs
node --test "scripts/__tests__/**/*.test.mjs"
node scripts/pack-release.mjs --dry-run
```

All must exit 0. Dry-run: every entry under `hephaestus/`, with `hephaestus/LICENSE`, and none of
the `packExcludes` paths.

## Repository guards

This repository is public and its history is permanent. Four layers keep personal data, real project names, and maintainer-only material out of it:

| Layer | What it blocks |
|---|---|
| `scripts/check-identity.mjs` | e-mail outside reserved domains and noreply, tokens and private keys, absolute home paths, names from the naming policy, tracked `_app-vault/`, `.app-work/`, `.hephaestus/`, `*.zip`, real `.env*`, and commit identities outside noreply. Reports path and class, never the value. |
| `.githooks/pre-commit` | runs the check on staged changes. Activate once per clone: `git config core.hooksPath .githooks`. |
| `.github/workflows/guard.yml` | runs the check, the kit validation, the docs pairs, the tests, and the release dry-run on every push and pull request, so a skipped hook is still caught. |
| GitHub settings | secret scanning and push protection on; `main` and `develop` reject force pushes and deletion. |

Real names to block live in `manifests/naming-policy.local.json` (gitignored, excluded from the zip); the shipped `naming-policy.json` never lists them. `_app-vault/` and `.app-work/` are maintainer-local: keep them on your machine and never re-add them with `git add -f`.

## Pack

```bash
node scripts/pack-release.mjs
```

Expect: `hephaestus-N.zip` at the repo root (already covered by `*.zip` in `.gitignore`).
`validate-skill-kit.mjs` and the packer ignore only this root release artifact; any other `.zip` is rejected.

Optional local smoke:

```bash
mkdir -p /tmp/hephaestus-skills && unzip -o hephaestus-N.zip -d /tmp/hephaestus-skills
test -f /tmp/hephaestus-skills/hephaestus/SKILL.md
```

## Integrate onto `main`

1. Open/update PR `develop` → `main` (or the merge allowed by repo policy).
2. Confirm the final release SHA is on `origin/main`.
3. Do not tag a commit that exists only on `develop`.

## Publish the GitHub Release

On the `main` SHA:

```bash
git tag -a "vN" -m "Hephaestus vN"
git push origin "vN"
gh release create "vN" "hephaestus-N.zip" \
  --title "Hephaestus vN" \
  --notes "Installable skill kit: unpack into your skills folder. Resulting folder: hephaestus/."
```

Proof:

```bash
gh release view "vN"
gh release view "vN" --json assets --jq '.assets[].name'
```

Expect: asset `hephaestus-N.zip`.

## Sync the public tree (optional, separate from the zip)

The zip is the end-user delivery. If the remote `main` tree should also mirror the kit without
development artifacts:

```bash
zsh scripts/publish-hephaestus.sh
```

This does not replace the GitHub Release and does not attach the zip. Excludes come from
`packExcludes` + `.git` + `hephaestus-*.zip`.

## Post-release

- [ ] Release URL recorded.
- [ ] Remove local `hephaestus-N.zip` if no longer needed (`rm hephaestus-N.zip`).
- [ ] Next work starts with a bump to `N+1` in the manifest (only when cutting the next release).

## First release (v1)

- Manifest version: `"1"`.
- Tag: `v1`.
- Artifact: `hephaestus-1.zip`.
- Content: post-`HEPHAESTUS_V1` trail state (13-phase pipeline, zip-release, DEC-002/003).

## Second release (v2)

- Manifest version: `"2"`.
- Tag: `v2`.
- Artifact: `hephaestus-2.zip`.
- Content: DEC-004 (adopt materializes canonical `DEC-NNN` in the same run); DEC-002 archive mirror (`.app-work/done/` removed; completed work moves to `archive/`).

## Third release (v3)

- Manifest version: `"3"`.
- Tag: `v3`.
- Artifact: `hephaestus-3.zip`.
- Content: agent posture and mandatory stop in `AGENTS.md` (Postura, mandatory stop, criteria-before-code, simplicity, surgical change, and invariants inside workflow steps 2 and 3); `CLAUDE.md` as the one-line `@AGENTS.md` bridge with the `checkClaudeBridge` package gate; `COMMANDS*` ships in the zip (removed from `packExcludes`); the documentation-pair gates honor `packExcludes` for fully excluded pairs.

## Fourth release (v4)

- Manifest version: `"4"`.
- Tag: `v4`.
- Artifact: `hephaestus-4.zip`.
- Content: self-contained `.app-work/` hygiene (`maintain` inventories the interior; INV9 `delete`/`condense`); closed process schema (`roadmap/`, `docs/`, `guides/legados/`; dated archive mirror); new patterns become pack candidates (not overlay folders). No auxiliary organization skill.

## Fifth release (v5)

- Manifest version: `"5"`.
- Tag: `v5`.
- Artifact: `hephaestus-5.zip`.
- Content: progressive disclosure for pipeline prompts and routing detectors; INV9 anti-invention matrix and strict regime/territory verification; deferred territory/regime routing; bilingual documentation header validation; release-pipeline canonical integration (`.app-work/releases/BUILD_AND_RELEASE.md` and receipt `.app-work/releases/RELEASE_v5.md`).


## Sixth release (v6)

- Manifest version: "6".
- Tag: v6.
- Artifact: hephaestus-6.zip.
- Content: pure skill packaging; resources/ and scripts/ excluded from release distribution (packExcludes); bundle size optimized to ~107 KB; standard hyphen formatting for skill ecosystem compliance.

## Seventh release (v7)

- Manifest version: `"7"`.
- Tag: `v7`.
- Artifact: `hephaestus-7.zip`.
- Content: English as the canonical kit language (DEC-007): `SKILL.md` + phase prompts are the execution entry; Portuguese lives only in `*.pt-BR.md` pairs (`SKILL.pt-BR.md` replaces `SKILL.en.md`); on procedural divergence, English wins. Also ships the adoption lifecycle already on `develop` (`meta.adoptionStatus`, `run-answers.json`, self-contained `DECISION_PROTOCOL` in the generated package).

## Eighth release (v8)

- Manifest version: `"8"`.
- Tag: `v8`.
- Artifact: `hephaestus-8.zip`.
- Content: systematic improvements round 2 (report `.app-work/melhorias-sistematicas-hephaestus-v7.md`) — findings ledger crossing phases (`schemas/findings.schema.json`; minted in `discover`/`validate`, consumed by `plan`, materialized by `compose` into the state); normative `Operation × regime` table in `plan.md` with the strict `checkPlanRegimePairs` gate in `validate-package.mjs`; destructive overwrite of a versioned contract (e.g. the `CLAUDE.md` bridge) is `destructive` in every mode; `issues/` visibility question with the `issues-visibility` reason and conservative default (ignore); run-to-run state handoff (commit/discard block); closeout without "re-run"; ISSUES templates moved to `templates/appwork/`; English-first cleanup of the remaining script comments and vault templates.

## Ninth release (v9)

- Manifest version: `"9"`.
- Tag: `v9`.
- Artifact: `hephaestus-9.zip`.
- Content: versioned content hygiene (SCHEMA 2.5): what never enters Git, text-only evidence, and one identity hygiene scan used by `discover`, `validate`, `preflight`, and `closeout` (hit in a composed artifact blocks, hit in a kept source becomes a pending, Git history is only reported); repository visibility covers every process folder; new universal rules in `AGENTS.md` (no personal data in versioned artifacts, noreply commit identity) and in the security/operational templates (identity scan gate, single-entry build and deploy); the shipped naming policy lists no real names. Repository: maintainer-only `_app-vault/` and `.app-work/` removed from the public history, and the guards above.

## Tenth release (v10)

- Manifest version: `"10"`.
- Tag: `v10`.
- Artifact: `hephaestus-10.zip`.
- Content: Atlas template norms now in the generated package — `domain_rules` requires looking up wire names (DTO/schema/error codes) before inventing a synonym; `operational_rules` only classifies closeout as `ready` when the full requested flow was observed running (mocked or held-back parts become `needs-followup`). The 13-phase procedure was already at parity with Atlas.

## Eleventh release (v11)

- Manifest version: `"11"`.
- Tag: `v11`.
- Artifact: `hephaestus-11.zip`.
- Content: clearer generated instructions for identifying an actual rule violation, recognizing unambiguous consent, continuing independent work, and running tests required by an applicable project rule; prompt and template guidelines enforcing complete code, prohibiting workarounds or escape hatches, preferring deterministic gates, and requiring proposing a clean pattern before implementing when one is absent.

## Twelfth release (v12)

- Manifest version: `"12"`.
- Tag: `v12`.
- Artifact: `hephaestus-12.zip`.
- Content: generic kit-maintained governance validator (`templates/project-rules/scripts/validate_project_rules.py`) installed at `project-rules/scripts/validate_project_rules.py`, hardened against false positives and false negatives across real repositories (canonical `_app-vault/` consultation allowed, project docs from `AGENTS.md` allowed, non-Markdown stack configs separated from governance prose, fenced code blocks stripped, `--allow-external` flag for verified location pointers, resolved-path and glob reachability, triage-table scoping, deterministic detection of pre-v11 `AGENTS.md` protocols, placeholders, and missing anchors); derived writes (`derivedFrom`), project defect-registry coexistence in `issues/`, sealed-artifact exceptions (`identity-hygiene-sealed`), and closed-list English folder names synced from upstream; mandatory `AGENTS.md` fixed-protocol upgrade gate in `maintain`, reverse reachability coverage in `compose`/`validate`, bilingual EN/PT-BR and schema-driven revalidation fixes in `scripts/validate-package.mjs`, and full automated test coverage (`validate-project-rules.test.mjs`, 237 tests passing).

## Fifteenth release (v15)

- Manifest version: `"15"`.
- The governance validator checks domain pointers, the feature vocabulary and the reverse index against decision headers. It reports missing fields and unsupported legacy formats explicitly.
- Both verification passes compare the coverage map with the run's fragments. Missing, duplicate and unknown IDs fail the gate.
- The operational template triggers validation on vault changes. The decision protocol and the package fixture follow the same contract.
