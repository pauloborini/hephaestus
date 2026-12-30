<!-- Idioma: [English](RELEASE.md) · **Português** -->

# Hephaestus — procedimento de release

Runbook do mantenedor. Não viaja no zip do usuário (`packExcludes`). Contrato de produto:
`DEC-003` no `_app-vault/` local do mantenedor (gitignored, nunca publicado).

## O que o usuário recebe

1. GitHub Release `vN` no repositório público.
2. Asset `hephaestus-N.zip`.
3. Ao descompactar na pasta de skills: `skills/hephaestus/` (raiz fixa, sobrescreve).

O zip contém skill, prompts, schemas, templates, catalog, references, LICENSE, os scripts de
validação necessários para `/hephaestus` funcionar sozinho e a referência de comandos
(`COMMANDS.md` / `COMMANDS.pt-BR.md`). Não contém `_app-vault/`, `.app-work/`, `RELEASE*`,
testes nem o publicador.

## Fonte da versão

| Peça | Valor |
|---|---|
| Canônico | `manifests/kit-manifest.json` → `"version": "N"` |
| Tag | `vN` (anotada, no SHA da `main`) |
| Zip | `hephaestus-N.zip` (gerado por `scripts/pack-release.mjs`) |
| Próxima | sempre `N+1` |

## Pré-flight

- [ ] Worktree limpa.
- [ ] Branch `develop` (ou a de corte) contém o conteúdo a publicar.
- [ ] `gh auth status` OK.
- [ ] Guardas ativas: `git config core.hooksPath` é `.githooks` e `git config user.email` é o endereço noreply do GitHub (ver Guardas do repositório).
- [ ] Versão em `kit-manifest.json` já é o `N` desta release (bump commitado).
- [ ] `main` receberá o SHA final antes da tag (merge/PR).

## Receber mudanças upstream aprovadas

A ordem das mudanças do kit é Atlas → Shared → este repositório. Depois dos gates do Atlas e do passe de paridade no Shared, execute na raiz deste repositório:

```bash
node scripts/sync-from-shared.mjs --check
node scripts/sync-from-shared.mjs --apply
```

Revise o diff resultante e atualize a documentação pública em português quando a mudança em inglês afetar o par correspondente. Esse script de handoff altera somente a working tree. Ele não gera zip, não commita, não faz push e não publica. A release continua sendo uma operação separada, executada diretamente aqui.

## Gates (obrigatórios)

Na raiz do repositório:

```bash
node scripts/check-identity.mjs
node scripts/validate-skill-kit.mjs
node scripts/check-public-docs.mjs
node --test "scripts/__tests__/**/*.test.mjs"
node scripts/pack-release.mjs --dry-run
```

Todos exit 0. Dry-run: toda entrada sob `hephaestus/`, com `hephaestus/LICENSE`, sem paths de
`packExcludes`.

## Guardas do repositório

Este repositório é público e o histórico é permanente. Quatro camadas mantêm fora dele dado pessoal, nome de projeto real e material só do mantenedor:

| Camada | O que barra |
|---|---|
| `scripts/check-identity.mjs` | e-mail fora de domínios reservados e noreply, tokens e chaves privadas, caminhos absolutos de usuário, nomes da política de nomes, `_app-vault/`, `.app-work/`, `.hephaestus/`, `*.zip` e `.env*` real versionados, e identidade de commit fora do noreply. Reporta caminho e classe, nunca o valor. |
| `.githooks/pre-commit` | roda a checagem nas mudanças staged. Ative uma vez por clone: `git config core.hooksPath .githooks`. |
| `.github/workflows/guard.yml` | roda a checagem, a validação do kit, os pares de documentação, os testes e o dry-run da release em todo push e pull request, então um hook pulado ainda é pego. |
| Configurações do GitHub | secret scanning e push protection ligados; `main` e `develop` recusam force push e remoção. |

Nomes reais a barrar ficam em `manifests/naming-policy.local.json` (gitignored, fora do zip); o `naming-policy.json` distribuído nunca os lista. `_app-vault/` e `.app-work/` são locais do mantenedor: ficam na sua máquina e nunca voltam com `git add -f`.

## Empacotar

```bash
node scripts/pack-release.mjs
```

Espera: `hephaestus-N.zip` na raiz (já coberto por `*.zip` no `.gitignore`).
`validate-skill-kit.mjs` e o empacotador ignoram apenas esse artefato de release na raiz; qualquer outro `.zip` é rejeitado.

Smoke local opcional:

```bash
mkdir -p /tmp/hephaestus-skills && unzip -o hephaestus-N.zip -d /tmp/hephaestus-skills
test -f /tmp/hephaestus-skills/hephaestus/SKILL.md
```

## Integrar na `main`

1. Abrir/atualizar PR `develop` → `main` (ou merge autorizado pela política do repo).
2. Confirmar que o SHA final da release está em `origin/main`.
3. Não taguear commit que ainda só existe em `develop`.

## Publicar GitHub Release

No SHA da `main`:

```bash
git tag -a "vN" -m "Hephaestus vN"
git push origin "vN"
gh release create "vN" "hephaestus-N.zip" \
  --title "Hephaestus vN" \
  --notes "Skill kit instalável: descompacte na pasta de skills. Pasta resultante: hephaestus/."
```

Prova:

```bash
gh release view "vN"
gh release view "vN" --json assets --jq '.assets[].name'
```

Espera: asset `hephaestus-N.zip`.

## Sincronizar árvore pública (opcional, separado do zip)

O zip é a entrega ao usuário final. Se a `main` remota também deve espelhar o kit sem
artefatos de desenvolvimento:

```bash
zsh scripts/publish-hephaestus.sh
```

Não substitui a GitHub Release; não anexa o zip. Exclusões vêm de `packExcludes` + `.git` +
`hephaestus-*.zip`.

## Pós-release

- [ ] URL da release anotada.
- [ ] Remover `hephaestus-N.zip` local se não for mais útil (`rm hephaestus-N.zip`).
- [ ] Próximo trabalho começa com bump para `N+1` no manifesto (só quando for cortar a próxima).

## Primeira release (v1)

- Versão manifesto: `"1"`.
- Tag: `v1`.
- Artefato: `hephaestus-1.zip`.
- Conteúdo: estado pós-trilha `HEPHAESTUS_V1` (pipeline 13 fases, zip-release, DEC-002/003).

## Segunda release (v2)

- Versão manifesto: `"2"`.
- Tag: `v2`.
- Artefato: `hephaestus-2.zip`.
- Conteúdo: DEC-004 (adopt materializa `DEC-NNN` canônico na mesma execução); DEC-002 espelho do archive (`.app-work/done/` removido; concluídos vão para `archive/`).

## Terceira release (v3)

- Versão manifesto: `"3"`.
- Tag: `v3`.
- Artefato: `hephaestus-3.zip`.
- Conteúdo: postura do agente e parada obrigatória no `AGENTS.md` (Postura, parada obrigatória, critério antes do código, simplicidade, mudança cirúrgica e invariantes dentro das etapas 2 e 3 do workflow); `CLAUDE.md` como ponte de uma linha `@AGENTS.md` com o gate de pacote `checkClaudeBridge`; `COMMANDS*` passa a viajar no zip (removido de `packExcludes`); os gates de pares de documentação respeitam `packExcludes` para par totalmente excluído.

## Quarta release (v4)

- Versão manifesto: `"4"`.
- Tag: `v4`.
- Artefato: `hephaestus-4.zip`.
- Conteúdo: higiene autocontida de `.app-work/` (`maintain` inventaria o interior; INV9 `delete`/`condense`); schema fechado de processo (`roadmap/`, `docs/`, `guides/legados/`; espelho de archive datado); padrão novo vira candidato de pack (não pasta via overlay). Sem skill auxiliar de organização.

## Quinta release (v5)

- Versão manifesto: `"5"`.
- Tag: `v5`.
- Artefato: `hephaestus-5.zip`.
- Conteúdo: divulgação progressiva (progressive disclosure) nos prompts de fases e detectores de rota; matriz de anti-invenção INV9 e verificação rigorosa de regimes por território; roteamento diferido de território/regime; validação aprimorada de cabeçalhos de documentação bilíngue e integridade de empacotamento; integração canônica do /release-pipeline (`.app-work/releases/BUILD_AND_RELEASE.md` e recibo `.app-work/releases/RELEASE_v5.md`).


## Sexto release (v6)

- Versão do manifesto: "6".
- Tag: v6.
- Artefato: hephaestus-6.zip.
- Conteúdo: empacotamento puro da skill; exclusão de resources/ e scripts/ do pacote de release (packExcludes); redução de tamanho para ~107 KB; conformidade de caracteres (hífens padrão) para instalação limpa no Gemini App e outros hosts.

## Sétima release (v7)

- Versão do manifesto: `"7"`.
- Tag: `v7`.
- Artefato: `hephaestus-7.zip`.
- Conteúdo: inglês como idioma canônico do kit (DEC-007): `SKILL.md` + prompts de fase são o entrypoint de execução; português só no par `*.pt-BR.md` (`SKILL.pt-BR.md` substitui `SKILL.en.md`); em divergência de procedimento, o inglês vence. Também inclui o ciclo de adoção já em `develop` (`meta.adoptionStatus`, `run-answers.json`, `DECISION_PROTOCOL` autocontido no pacote gerado).

## Oitava release (v8)

- Versão do manifesto: `"8"`.
- Tag: `v8`.
- Artefato: `hephaestus-8.zip`.
- Conteúdo: 2ª rodada de melhorias sistemáticas (relatório `.app-work/melhorias-sistematicas-hephaestus-v7.md`) — ledger de findings atravessando fases (`schemas/findings.schema.json`; cunhado em `discover`/`validate`, consumido pelo `plan`, materializado pelo `compose` no state); tabela normativa `Operation × regime` no `plan.md` com o gate estrito `checkPlanRegimePairs` no `validate-package.mjs`; overwrite destrutivo de contrato versionado (ex.: ponte `CLAUDE.md`) passa a ser `destructive` em todo modo; pergunta de visibilidade do `issues/` com reason `issues-visibility` e default conservador (ignorar); handoff de state entre runs (bloco commit/descarte); closeout sem "re-run"; templates ISSUES movidos para `templates/appwork/`; limpeza English-first dos comentários restantes em scripts e templates de vault.

## Nona release (v9)

- Versão no manifesto: `"9"`.
- Tag: `v9`.
- Artefato: `hephaestus-9.zip`.
- Conteúdo: higiene do conteúdo versionado (SCHEMA 2.5): o que nunca entra no Git, provas só em texto e uma varredura de identidade usada por `discover`, `validate`, `preflight` e `closeout` (achado em artefato composto bloqueia, em fonte mantida vira pendência, histórico do Git só é reportado); a visibilidade do repositório cobre todas as pastas de processo; regras universais novas no `AGENTS.md` (sem dado pessoal em artefato versionado, identidade de commit noreply) e nos templates de segurança e operação (gate de varredura de identidade, build e deploy por entrada única); a política de nomes distribuída não lista nomes reais. Repositório: `_app-vault/` e `.app-work/` do mantenedor removidos do histórico público, e as guardas acima.

## Décima release (v10)

- Versão no manifesto: `"10"`.
- Tag: `v10`.
- Artefato: `hephaestus-10.zip`.
- Conteúdo: normas de template do Atlas no pacote gerado — `domain_rules` exige consultar o nome de fio (DTO/schema/códigos de erro) antes de inventar sinônimo; `operational_rules` só classifica o closeout como `ready` quando o fluxo pedido foi observado rodando (parte mockada ou retida vira `needs-followup`). O procedimento de 13 fases já estava em paridade com o Atlas.

## Décima primeira release (v11)

- Versão no manifesto: `"11"`.
- Tag: `v11`.
- Artefato: `hephaestus-11.zip`.
- Conteúdo: instruções geradas mais claras para identificar violações reais de regras, reconhecer consentimento inequívoco, continuar trabalho independente e executar testes exigidos por regra aplicável do projeto; diretrizes em prompts e templates para exigir código completo, proibir workarounds ou escape hatches, priorizar gates determinísticos e exigir propor padrão limpo antes de implementar na ausência de convenção prévia.

## Décima segunda release (v12)

- Versão no manifesto: `"12"`.
- Tag: `v12`.
- Artefato: `hephaestus-12.zip`.
- Conteúdo: validador de governança genérico mantido pelo kit (`templates/project-rules/scripts/validate_project_rules.py`) instalado em `project-rules/scripts/validate_project_rules.py`, endurecido contra falsos positivos e falsos negativos em repositórios reais (consulta canônica a `_app-vault/` permitida, docs do projeto a partir de `AGENTS.md` permitidos, configs técnicas fora de prosa Markdown separadas, blocos de código cercados isolados, flag `--allow-external` para ponteiros de localização verificados, alcançabilidade por caminho resolvido e expansão de globs, escopo na tabela de triagem e detecção determinística de protocolo `AGENTS.md` pré-v11, placeholders e âncoras ausentes); escritas derivadas (`derivedFrom`), coexistência do registro de defeitos do projeto em `issues/`, exceções de artefatos selados (`identity-hygiene-sealed`) e nomes de pastas em inglês na lista fechada; bloqueio de upgrade do protocolo fixo do `AGENTS.md` em `maintain`, cobertura reversa de alcançabilidade em `compose`/`validate`, suporte EN/PT-BR e enums pelo schema em `scripts/validate-package.mjs`, além de cobertura automatizada completa (`validate-project-rules.test.mjs`, 237 testes aprovados).

## Décima quinta release (v15)

- Versão no manifesto: `"15"`.
- O validador de governança confere os apontadores de domínio, o vocabulário de features e o índice reverso com os cabeçalhos das decisões. Campos ausentes e formatos legados sem suporte geram avisos explícitos.
- As duas etapas de verificação comparam o mapa de cobertura com os fragmentos da execução. IDs ausentes, duplicados ou desconhecidos reprovam o gate.
- O template operacional aciona a validação em alterações do vault. O protocolo de decisões e a fixture do pacote seguem o mesmo contrato.
