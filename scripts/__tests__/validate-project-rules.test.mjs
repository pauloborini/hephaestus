// Cobertura automatizada de `templates/project-rules/scripts/validate_project_rules.py`
// e dos gates de contrato raiz/idioma/revalidação em `scripts/validate-package.mjs`.
import { test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { REPO_ROOT, mkdtemp, writeFile, writeJson, runNode } from "./helpers/fs-utils.mjs";
import { makeValidPackage, THE_13_PHASES } from "./helpers/package-fixture.mjs";

const VALIDATOR_PY = path.join(
  REPO_ROOT,
  "templates",
  "project-rules",
  "scripts",
  "validate_project_rules.py",
);

const runPyValidator = (rootDir, extraArgs = []) => {
  const result = spawnSync("python3", ["-B", VALIDATOR_PY, "--root", rootDir, ...extraArgs], {
    encoding: "utf8",
    cwd: REPO_ROOT,
  });
  return {
    status: result.status,
    stdout: result.stdout ?? "",
    stderr: result.stderr ?? "",
  };
};

// Instancia um pacote completo a partir dos templates reais do kit, preenchendo
// apenas os marcadores de síntese (sem editar regras fixas do protocolo).
const instantiateFromTemplates = (root) => {
  writeFile(root, ".gitignore", ".hephaestus/\n");
  writeFile(root, "CLAUDE.md", "@AGENTS.md\n");

  const agentsTemplate = fs.readFileSync(
    path.join(REPO_ROOT, "templates", "AGENTS.md.template"),
    "utf8",
  );
  const agents = agentsTemplate
    .replace("# <Project name> — agent contract", "# Demo App — agent contract")
    .replace(
      /<fill in during synthesis: the agent's role[\s\S]*?states\.">/,
      "Act as a senior engineer. Preserve layered architecture and explicit contracts.",
    )
    .replace(
      /<fill in during synthesis: diff gates[\s\S]*?validate_project_rules\.py`">/,
      "Code diff: `npm run typecheck`; governance diff: `python3 project-rules/scripts/validate_project_rules.py`.",
    )
    .replace(
      "<fill in during synthesis for the project — the title may be adjusted (e.g.: \"Monorepo and documentation\") :>",
      "",
    )
    .replace(
      /<fill in during synthesis for the project[^>]*>/,
      "Repository overview:",
    )
    .replace(
      "<Main apps/packages/folders and their roles; for a single-app repository, the root and relevant folders>",
      "`src/` holds the application code; `README.md` documents local setup",
    )
    .replace(
      /<list the generated indexes[\s\S]*?referenced here>/,
      "indexes (`feature`, `ui`, `contract`, `navigation`, `shared`, `security`, `diagnostic`, `refactoring`, `testing`), rules, references, contracts, and `scripts/validate_project_rules.py`",
    )
    .replace(
      /<fill in during synthesis: the project's default language[^>]*>/,
      "English",
    )
    .replace(
      /<fill in during synthesis: project-specific universal rules[^>]*>/,
      "All public API changes keep backward compatibility.",
    );
  writeFile(root, "AGENTS.md", agents);
  writeFile(root, "README.md", "# Demo App\n");

  for (const subdir of ["index", "rules", "reference"]) {
    const srcDir = path.join(REPO_ROOT, "templates", "project-rules", subdir);
    for (const file of fs.readdirSync(srcDir)) {
      if (!file.endsWith(".template")) continue;
      const targetName = file.slice(0, -".template".length);
      const body = fs.readFileSync(path.join(srcDir, file), "utf8");
      writeFile(root, path.join("project-rules", subdir, targetName), body);
    }
  }
  fs.mkdirSync(path.join(root, "project-rules", "scripts"), { recursive: true });
  fs.copyFileSync(
    VALIDATOR_PY,
    path.join(root, "project-rules", "scripts", "validate_project_rules.py"),
  );
  writeFile(root, "project-rules/contracts/api.openapi.json", '{"openapi":"3.1.0"}\n');

  // Vault e .app-work mínimos a partir dos templates do kit.
  writeFile(
    root,
    "_app-vault/INDEX.md",
    fs.readFileSync(path.join(REPO_ROOT, "templates", "vault", "INDEX_TEMPLATE.md"), "utf8"),
  );
  writeFile(
    root,
    "_app-vault/docs/TEMPLATES/DECISION_PROTOCOL.md",
    fs.readFileSync(
      path.join(REPO_ROOT, "templates", "vault", "DECISION_PROTOCOL.md.template"),
      "utf8",
    ),
  );
  writeFile(
    root,
    "_app-vault/docs/decisions/plans-and-quotas.md",
    "# Plans and quotas\n\nAffects: [login, billing, dashboard]\n\n### DEC-001 — Free quota\n\nFree plan allows 10 exports/mo.\n",
  );
  writeFile(
    root,
    "_app-vault/docs/decisions/authentication.md",
    "# Authentication\n\nAffects: [login, onboarding]\n\n### DEC-002 — Access\n\nSign in before onboarding.\n",
  );
  writeFile(
    root,
    "_app-vault/docs/decisions/payments.md",
    "# Payments\n\nAffects: [billing]\n\n### DEC-003 — Invoice\n\nIssue an invoice on payment.\n",
  );
  writeFile(
    root,
    ".app-work/INDEX.md",
    fs.readFileSync(path.join(REPO_ROOT, "templates", "appwork", "INDEX_TEMPLATE.md"), "utf8"),
  );
  return root;
};

const makeMinimalV11Repo = (root) => {
  writeFile(root, "CLAUDE.md", "@AGENTS.md\n");
  writeFile(
    root,
    "AGENTS.md",
    [
      "# Demo — agent contract",
      "",
      "## Mandatory workflow",
      "",
      "### 1. Triage",
      "",
      "| Type | Dominant scope |",
      "|---|---|",
      "| `feature` | feature code |",
      "",
      "### 2. Context",
      "",
      "1. Read `project-rules/index/<type>.md`.",
      "",
      "```text",
      "⛔ STOP: HARD BOUNDARY",
      " Rule/condition: <rule>",
      "```",
      "",
      "### 3. Execution",
      "",
      "**No escape hatches.** Do not leave `TODO`/`FIXME` comments.",
      "",
      "## Repository structure and documentation",
      "",
      "- Living product: `_app-vault/INDEX.md`; protocol: `_app-vault/docs/TEMPLATES/DECISION_PROTOCOL.md`.",
      "- Process: `.app-work/INDEX.md`. Each folder has its own `README.md`.",
      "",
      "## Product",
      "",
      "- `_app-vault/INDEX.md` is a map. `INDEX.md` is a pointer, not content.",
      "- `.app-work/` is process: never a rule input.",
      "",
      "## Universal rules",
      "",
      "- Check `git config user.email` before committing.",
      "",
    ].join("\n"),
  );
  writeFile(
    root,
    "project-rules/index/feature.md",
    [
      "# INDEX: FEATURE",
      "",
      "## Required",
      "",
      "1. `project-rules/rules/operational_rules.md`",
      "",
    ].join("\n"),
  );
  writeFile(root, "project-rules/rules/operational_rules.md", "# RULES: OPERATIONAL\n");
  writeFile(root, "_app-vault/INDEX.md", "# Vault\n");
  writeFile(root, "_app-vault/docs/TEMPLATES/DECISION_PROTOCOL.md", "# Protocol\n");
  writeFile(root, "_app-vault/docs/decisions/billing.md", "# Billing\n\n### DEC-001 — Quota\n\nRule.\n");
  writeFile(root, "_app-vault/specs/api.md", "# API Spec\n");
  writeFile(root, ".app-work/INDEX.md", "# Process\n");
  return root;
};

test("templates: pacote instanciado de templates/ passa no validate_project_rules.py e no validate-package.mjs com zero violações", () => {
  const pkg = instantiateFromTemplates(mkdtemp("hep-tpl-valid-"));
  const py = runPyValidator(pkg);
  assert.equal(py.status, 0, `${py.stdout}\n${py.stderr}`);
  assert.match(py.stdout, /zero external dependency; graph reachable/);
  assert.match(py.stdout, /vault index: checked/);

  const js = runNode(["scripts/validate-package.mjs", pkg]);
  assert.equal(js.status, 0, `${js.stdout}\n${js.stderr}`);
});

test("CLAUDE.md: aceita @AGENTS.md e symlink relativo; reprova ausente, conteúdo paralelo, AGENTS.md sem @ e symlink errado", () => {
  const validBridge = makeMinimalV11Repo(mkdtemp("hep-claude-ok-"));
  assert.equal(runPyValidator(validBridge).status, 0);

  const validSymlink = makeMinimalV11Repo(mkdtemp("hep-claude-sym-"));
  fs.rmSync(path.join(validSymlink, "CLAUDE.md"));
  fs.symlinkSync("AGENTS.md", path.join(validSymlink, "CLAUDE.md"));
  assert.equal(runPyValidator(validSymlink).status, 0);

  const missing = makeMinimalV11Repo(mkdtemp("hep-claude-miss-"));
  fs.rmSync(path.join(missing, "CLAUDE.md"));
  const rMissing = runPyValidator(missing);
  assert.equal(rMissing.status, 1);
  assert.match(rMissing.stdout, /\[missing_claude_contract\]/);

  const noAt = makeMinimalV11Repo(mkdtemp("hep-claude-noat-"));
  writeFile(noAt, "CLAUDE.md", "AGENTS.md\n");
  const rNoAt = runPyValidator(noAt);
  assert.equal(rNoAt.status, 1);
  assert.match(rNoAt.stdout, /\[invalid_claude_content\]/);

  const badSymlink = makeMinimalV11Repo(mkdtemp("hep-claude-badsym-"));
  fs.rmSync(path.join(badSymlink, "CLAUDE.md"));
  fs.symlinkSync("README.md", path.join(badSymlink, "CLAUDE.md"));
  const rBadSym = runPyValidator(badSymlink);
  assert.equal(rBadSym.status, 1);
  assert.match(rBadSym.stdout, /\[invalid_claude_symlink\]/);
});

test("AGENTS.md: reprova placeholders de síntese, protocolo pré-v11 (Parada obrigatória), ausência de cláusulas v11 e âncoras ausentes", () => {
  const placeholder = makeMinimalV11Repo(mkdtemp("hep-agents-ph-"));
  writeFile(
    placeholder,
    "AGENTS.md",
    fs.readFileSync(path.join(placeholder, "AGENTS.md"), "utf8") +
      "\n- <fill in during synthesis: real gate>\n",
  );
  const rPh = runPyValidator(placeholder);
  assert.equal(rPh.status, 1);
  assert.match(rPh.stdout, /\[unfilled_placeholder\]/);

  const oldStop = makeMinimalV11Repo(mkdtemp("hep-agents-old-"));
  writeFile(
    oldStop,
    "AGENTS.md",
    fs
      .readFileSync(path.join(oldStop, "AGENTS.md"), "utf8")
      .replace("⛔ STOP: HARD BOUNDARY", "**Parada obrigatória.**\n⛔ PARADA: VIOLANDO REGRA DO PROJETO"),
  );
  const rOld = runPyValidator(oldStop);
  assert.equal(rOld.status, 1);
  assert.match(rOld.stdout, /\[obsolete_agents_protocol\]/);

  const ptHardBoundary = makeMinimalV11Repo(mkdtemp("hep-agents-pt-"));
  writeFile(
    ptHardBoundary,
    "AGENTS.md",
    fs
      .readFileSync(path.join(ptHardBoundary, "AGENTS.md"), "utf8")
      .replace("⛔ STOP: HARD BOUNDARY", "⛔ PARADA: LIMITE INTRANSPONÍVEL"),
  );
  assert.equal(runPyValidator(ptHardBoundary).status, 0);

  const missingV11 = makeMinimalV11Repo(mkdtemp("hep-agents-nov11-"));
  writeFile(
    missingV11,
    "AGENTS.md",
    fs
      .readFileSync(path.join(missingV11, "AGENTS.md"), "utf8")
      .replace("`TODO`/`FIXME`", "pendências")
      .replace("`git config user.email`", "email"),
  );
  const rNoV11 = runPyValidator(missingV11);
  assert.equal(rNoV11.status, 1);
  assert.match(rNoV11.stdout, /no-escape-hatches/);
  assert.match(rNoV11.stdout, /commit-identity/);

  const missingAnchors = makeMinimalV11Repo(mkdtemp("hep-agents-noanchor-"));
  writeFile(
    missingAnchors,
    "AGENTS.md",
    fs
      .readFileSync(path.join(missingAnchors, "AGENTS.md"), "utf8")
      .replaceAll("_app-vault/docs/TEMPLATES/DECISION_PROTOCOL.md", "protocol"),
  );
  const rAnchor = runPyValidator(missingAnchors);
  assert.equal(rAnchor.status, 1);
  assert.match(rAnchor.stdout, /\[missing_root_anchor\]/);
});

test("triage table: tabela adicional em AGENTS.md (ex.: gates) não dispara falso missing_required_index; índice ausente ou extra reprova", () => {
  const extraTable = makeMinimalV11Repo(mkdtemp("hep-table-extra-"));
  writeFile(
    extraTable,
    "AGENTS.md",
    fs.readFileSync(path.join(extraTable, "AGENTS.md"), "utf8") +
      "\n### 4. Validation\n\n| ID | Command |\n|---|---|\n| `analyze` | `npm run typecheck` |\n",
  );
  assert.equal(runPyValidator(extraTable).status, 0);

  writeFile(extraTable, "project-rules/index/ghost.md", "# INDEX: GHOST\n\n1. `operational_rules.md`\n");
  const rExtra = runPyValidator(extraTable);
  assert.equal(rExtra.status, 1);
  assert.match(rExtra.stdout, /\[unexpected_index\].*index without a matching type/);

  const missingIdx = makeMinimalV11Repo(mkdtemp("hep-table-miss-"));
  writeFile(
    missingIdx,
    "AGENTS.md",
    fs
      .readFileSync(path.join(missingIdx, "AGENTS.md"), "utf8")
      .replace("| `feature` | feature code |", "| `feature` | feature code |\n| `contract` | DTO |"),
  );
  const rMiss = runPyValidator(missingIdx);
  assert.equal(rMiss.status, 1);
  assert.match(rMiss.stdout, /\[missing_required_index\].*`contract`/);
});

test("referências: docs do projeto a partir de AGENTS.md, consulta canônica a _app-vault/ e configs .json/.yaml não geram falso positivo", () => {
  const repo = makeMinimalV11Repo(mkdtemp("hep-refs-ok-"));
  writeFile(repo, "README.md", "# Demo\n");
  writeFile(repo, "CHANGELOG.md", "# Changelog\n");
  writeFile(repo, "docs/architecture.md", "# Arch\n");
  writeFile(repo, "package.json", "{}\n");
  writeFile(repo, "firebase.json", "{}\n");
  writeFile(repo, "pubspec.yaml", "name: demo\n");
  writeFile(
    repo,
    "AGENTS.md",
    fs.readFileSync(path.join(repo, "AGENTS.md"), "utf8") +
      "\n- Docs: `README.md`, `CHANGELOG.md`, and `docs/architecture.md`.\n" +
      "- Env pattern: `apps/<app>/.env.dev|prod`.\n",
  );
  writeFile(
    repo,
    "project-rules/index/feature.md",
    [
      "# INDEX: FEATURE",
      "",
      "## Required",
      "",
      "1. `project-rules/rules/operational_rules.md`",
      "",
      "## References",
      "",
      "- `secret_scan_allowlist.json`: allowlist de falsos positivos.",
      "",
    ].join("\n"),
  );
  writeFile(
    repo,
    "project-rules/reference/secret_scan_allowlist.json",
    JSON.stringify(
      [{ path: ".app-work/archive/perguntas/demo/OPEN_QUESTIONS.md", valueHash: "abc" }],
      null,
      2,
    ),
  );
  writeFile(
    repo,
    "project-rules/rules/operational_rules.md",
    [
      "# RULES: OPERATIONAL",
      "",
      "- Product rule: see `_app-vault/docs/decisions/billing.md`, `../../_app-vault/docs/decisions/billing.md`, `_app-vault/specs/api.md`, and `_app-vault/docs/TEMPLATES/DECISION_PROTOCOL.md`.",
      "- Config files: `package.json`, `firebase.json`, `pubspec.yaml`, `.vscode/launch.json`, `apps/app/config/dart_defines.$(MOBILE_APP_ENV).json`, and never commit `.example.json` replacements.",
      "- Backups live in `.app-work/private/backups/<timestamp>/` and QA defines in `.app-work/private/qa/sandbox.json`.",
      "- Allowlist lives in `project-rules/reference/secret_scan_allowlist.json`.",
      "",
      "```markdown",
      "Example snippet referencing docs/not-real.md and missing_in_codeblock.md",
      "```",
      "",
    ].join("\n"),
  );

  const res = runPyValidator(repo);
  assert.equal(res.status, 0, `${res.stdout}\n${res.stderr}`);
});

test("dependências externas e quebradas: reprova .app-work/*.md, _app-vault/ fora do SCHEMA §2, padrão externo docs/*.md, json ausente em project-rules/ e link quebrado", () => {
  const repo = makeMinimalV11Repo(mkdtemp("hep-refs-bad-"));
  writeFile(repo, ".app-work/docs/CHECKLIST.md", "# Checklist\n");
  writeFile(repo, "_app-vault/archive/legacy.md", "# Legacy\n");
  writeFile(repo, "docs/legacy/a.md", "# Legacy\n");
  writeFile(
    repo,
    "project-rules/rules/operational_rules.md",
    [
      "# RULES: OPERATIONAL",
      "",
      "- Bad process dep: `.app-work/docs/CHECKLIST.md`",
      "- Bad non-canonical vault: `_app-vault/archive/legacy.md`",
      "- Broken canonical vault: `_app-vault/docs/decisions/missing.md`",
      "- Bad external pattern: `docs/legacy/*.md`",
      "- Missing json inside project-rules: `project-rules/reference/missing.json`",
      "- Explicit broken link: [broken](INDEX.md)",
      "",
    ].join("\n"),
  );

  const res = runPyValidator(repo);
  assert.equal(res.status, 1, res.stdout);
  assert.match(res.stdout, /\[external_governance_dependency\] \.app-work\/docs\/CHECKLIST\.md/);
  assert.match(res.stdout, /\[external_governance_dependency\] _app-vault\/archive\/legacy\.md/);
  assert.match(res.stdout, /\[missing_governance_reference\] _app-vault\/docs\/decisions\/missing\.md/);
  assert.match(res.stdout, /\[external_governance_pattern\] docs\/legacy\/\*\.md/);
  assert.match(res.stdout, /\[missing_governance_reference\] project-rules\/reference\/missing\.json/);
  assert.match(res.stdout, /\[missing_governance_reference\] INDEX\.md does not exist/);
});

test("--allow-external e --extra-source: permite ponteiro verificado e continua exigindo existência em disco", () => {
  const repo = makeMinimalV11Repo(mkdtemp("hep-flags-"));
  writeFile(repo, ".app-work/issues/BUG_REGISTRY.md", "# Bugs\n");
  writeFile(repo, "docs/legal/terms.md", "# Terms\n");
  writeFile(repo, ".github/prompts/update.md", "# Prompt\n\nFollow `project-rules/rules/operational_rules.md`.\n");
  writeFile(
    repo,
    "project-rules/rules/operational_rules.md",
    [
      "# RULES: OPERATIONAL",
      "",
      "- Record bugs in `.app-work/issues/BUG_REGISTRY.md`.",
      "- Legal text: `docs/legal/terms.md`.",
      "",
    ].join("\n"),
  );

  // Sem flags, reprova os dois ponteiros externos.
  assert.equal(runPyValidator(repo).status, 1);

  // Com --allow-external e --extra-source, passa com zero violações.
  const ok = runPyValidator(repo, [
    "--allow-external",
    ".app-work/issues/BUG_REGISTRY.md",
    "--allow-external",
    "docs/legal/",
    "--extra-source",
    ".github/prompts/update.md",
  ]);
  assert.equal(ok.status, 0, `${ok.stdout}\n${ok.stderr}`);

  // Se o arquivo permitido sumir do disco, continua falhando como missing_governance_reference.
  fs.rmSync(path.join(repo, ".app-work/issues/BUG_REGISTRY.md"));
  const missing = runPyValidator(repo, [
    "--allow-external",
    ".app-work/issues/BUG_REGISTRY.md",
    "--allow-external",
    "docs/legal/",
  ]);
  assert.equal(missing.status, 1);
  assert.match(missing.stdout, /\[missing_governance_reference\] \.app-work\/issues\/BUG_REGISTRY\.md/);
});

test("alcançabilidade: expande globs em project-rules/contracts/, reprova órfãos e não mascara colisão de basename", () => {
  const repo = makeMinimalV11Repo(mkdtemp("hep-reach-"));
  writeFile(repo, "project-rules/contracts/payments.openapi.json", "{}\n");
  writeFile(repo, "project-rules/rules/security.md", "# Security rules\n");
  writeFile(repo, "project-rules/reference/security.md", "# Security reference (orphan)\n");
  writeFile(
    repo,
    "project-rules/index/feature.md",
    [
      "# INDEX: FEATURE",
      "",
      "## Required",
      "",
      "1. `project-rules/rules/operational_rules.md`",
      "2. `project-rules/rules/security.md`",
      "",
      "## References",
      "",
      "- `project-rules/contracts/*.openapi.json`: REST contract.",
      "",
    ].join("\n"),
  );

  const res = runPyValidator(repo);
  assert.equal(res.status, 1, res.stdout);
  // contracts/payments.openapi.json foi alcançado pelo glob -> NÃO aparece como órfão.
  assert.doesNotMatch(res.stdout, /payments\.openapi\.json/);
  // reference/security.md tem o mesmo basename de rules/security.md, mas não foi referenciado -> DEVE reprovar!
  assert.match(res.stdout, /project-rules\/reference\/security\.md:1: \[not_reachable_from_index\]/);
});

test("validate-package.mjs: aceita AGENTS.md e DECISION_PROTOCOL.md em inglês, reprova Parada obrigatória pré-v11 e aceita revalidation identity-hygiene + chave kebab-case", () => {
  // 1. Pacote com AGENTS.md e DECISION_PROTOCOL.md em inglês + revalidation identity-hygiene
  const pkg = mkdtemp("hep-valpkg-en-");
  makeValidPackage(pkg);
  writeFile(
    pkg,
    "AGENTS.md",
    [
      "# Demo — agent contract",
      "",
      "Living product: `_app-vault/INDEX.md`; protocol: `_app-vault/docs/TEMPLATES/DECISION_PROTOCOL.md`.",
      "Process: `.app-work/INDEX.md`. `.app-work/` is process: never a rule input.",
      "",
    ].join("\n"),
  );
  writeFile(
    pkg,
    "_app-vault/docs/decisions/billing.md",
    "# Billing\n\nAffects: [billing]\n\n### DEC-001 — Quota\n\nFree plan allows 5 projects.\n",
  );
  writeFile(
    pkg,
    "_app-vault/docs/TEMPLATES/DECISION_PROTOCOL.md",
    fs.readFileSync(
      path.join(REPO_ROOT, "templates", "vault", "DECISION_PROTOCOL.md.template"),
      "utf8",
    ),
  );
  const phaseStates = {};
  for (const phase of THE_13_PHASES) {
    phaseStates[phase] = { status: phase === "interview" ? "validated" : "not_started" };
  }
  writeJson(pkg, ".hephaestus/manifests/run-state.json", {
    runId: "run-reval",
    status: "running",
    currentPhase: "route",
    phaseStates,
    artifactsWritten: [],
    revalidation: {
      requiredFrom: "compose",
      reason: "identity-hygiene",
      invalidates: ["compose"],
      answerKeys: ["issues-visibility"],
      attempt: 1,
    },
    lastUpdatedAt: "2026-11-30T00:00:00.000Z",
  });

  const ok = runNode(["scripts/validate-package.mjs", pkg]);
  assert.equal(ok.status, 0, `${ok.stdout}\n${ok.stderr}`);

  // 2. AGENTS.md com protocolo pré-v11 (Parada obrigatória) reprova no validate-package.mjs
  const oldPkg = mkdtemp("hep-valpkg-old-");
  makeValidPackage(oldPkg);
  writeFile(
    oldPkg,
    "AGENTS.md",
    fs.readFileSync(path.join(oldPkg, "AGENTS.md"), "utf8") +
      "\n3. **Parada obrigatória.** Emita ⛔ PARADA: VIOLANDO REGRA DO PROJETO.\n",
  );
  const failOld = runNode(["scripts/validate-package.mjs", oldPkg]);
  assert.equal(failOld.status, 1, failOld.stdout);
  assert.match(failOld.stderr, /obsolete pre-v11/);
});
