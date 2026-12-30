#!/usr/bin/env python3
"""Validate that the project governance (AGENTS.md + project-rules/) is self-contained and reachable.

Installed by the hephaestus kit as `project-rules/scripts/validate_project_rules.py`, byte for byte
identical to the kit copy; project-specific needs go through command-line flags, never edits.

Checks:
- root contract: `AGENTS.md` exists, has no unfilled synthesis placeholders, uses the current
  hard-boundary / no-escape-hatches / commit-identity protocol, and anchors `_app-vault/INDEX.md`,
  `.app-work/INDEX.md`, and (when decisions exist) `_app-vault/docs/TEMPLATES/DECISION_PROTOCOL.md`;
  `CLAUDE.md` is the `@AGENTS.md` bridge or a relative symlink to `AGENTS.md`;
- indexes: `project-rules/index/` exists, and when `AGENTS.md` declares a triage type table,
  every declared type has an index and every index has a declared type;
- broken reference: a cited governance file that does not exist;
- external dependency: a governance prose file citing a Markdown document outside `project-rules/`
  (`AGENTS.md`/`CLAUDE.md` may also cite existing project docs inside the repository;
  `project-rules/` may also consult canonical `_app-vault/` files and explicit `--allow-external`
  location pointers; technical `.json`/`.yaml`/`.yml` files outside `project-rules/` are code/config,
  not governance prose; data files inside `project-rules/` are validated as targets, not prose);
- vault index: domain pointers, feature vocabulary and the reverse projection of Affects;
- orphan: a file in `project-rules/{rules,reference,contracts}/` reached by no index.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Set, Tuple


GOVERNANCE_SUFFIXES = {".md", ".json", ".yaml", ".yml"}
DOC_SUFFIXES = {".md"}
PATTERN_MARKERS = ("<", ">", "*", "{", "}", "$", "|")
BARE_CONVENTIONAL_NAMES = frozenset({"INDEX.md", "README.md"})
VAULT_ROOT_NAMES = ("_app-vault", ".app-vault")
VAULT_ALLOWED_SUBPATHS = (
    ("INDEX.md",),
    ("docs", "decisions"),
    ("docs", "TEMPLATES"),
    ("specs",),
)
ROOT_ANCHORED_PREFIXES = ("project-rules/", "_app-vault/", ".app-vault/", ".app-work/")
RULES_SUBDIR_PREFIXES = ("index/", "rules/", "reference/", "contracts/")

RAW_PATH_RE = re.compile(
    r"(?<![\w])(?P<path>(?:\.{1,2}/|/)?(?:[\w.<>{}$|*-]+/)*"
    r"[\w.<>{}$|*-]+\.(?:md|json|ya?ml))\b"
)
INLINE_PATH_RE = re.compile(r"`(?P<path>[^`\s]+\.(?:md|json|ya?ml))`")
LINK_PATH_RE = re.compile(r"\]\((?P<path>[^)\n]+\.(?:md|json|ya?ml)(?:#[^)\n]+)?)\)")
INLINE_GLOB_RE = re.compile(
    r"`(?P<path>[^`\s]*/[^`\s]*(?:\*|<[^>`\s]+>|\{[^}`\s]+\}|\$[({][^)`}\s]+[)}])[^`\s]*)`"
)
RAW_GLOB_RE = re.compile(
    r"(?<![\w])(?P<path>(?:\.{1,2}/|/)?(?:[\w.-]+/)+[\w.<>{}$|*-]+)"
)
TYPE_ROW_RE = re.compile(r"^\|\s*`(?P<type>[a-z0-9][a-z0-9_-]*)`\s*\|", re.MULTILINE)
TRIAGE_HEADING_RE = re.compile(
    r"^#{2,3}\s+(?:\d+\.\s*)?(?:Triage|Triagem)\b.*$",
    re.MULTILINE | re.IGNORECASE,
)
ANY_HEADING_RE = re.compile(r"^#{1,3}\s+", re.MULTILINE)
URL_RE = re.compile(r"[a-z][a-z0-9+.-]*://[^\s)`>\]]+", re.IGNORECASE)
PLACEHOLDER_TOKEN_RE = re.compile(r"<[^>/]+>|\{[^}/]+\}|\$[({][^)}/]+[)}]")

SYNTHESIS_PLACEHOLDER_RE = re.compile(
    r"<(?:fill in during synthesis\b[^>]*|preencher\b[^>]*|Project name|Nome do projeto)>",
    re.IGNORECASE,
)
OBSOLETE_STOP_RE = re.compile(
    r"\*\*(?:Parada obrigat[oó]ria|Mandatory stop)\b"
    r"|⛔\s*(?:PARADA:\s*VIOLANDO REGRA|STOP:\s*VIOLATING\s+(?:PROJECT\s+)?RULE)",
    re.IGNORECASE,
)
V11_HARD_BOUNDARY_RE = re.compile(
    r"⛔\s*(?:STOP:\s*HARD BOUNDARY|PARADA:\s*LIMITE INTRANSPON[ÍI]VEL)"
)
V11_NO_ESCAPE_HATCH_RE = re.compile(r"\bTODO\b[^\n]{0,12}\bFIXME\b")


@dataclass(frozen=True)
class Violation:
    path: str
    line: int
    rule: str
    detail: str


class Project:
    def __init__(
        self,
        root: Path,
        extra_sources: Sequence[str],
        allow_external: Sequence[str] = (),
    ) -> None:
        self.root = root.resolve()
        self.rules = self.root / "project-rules"
        self.contracts = self.rules / "contracts"
        self.root_documents = (self.root / "AGENTS.md", self.root / "CLAUDE.md")
        self.extra_sources = tuple(self.root / item for item in extra_sources)
        self.allowed_external_files: Set[Path] = set()
        self.allowed_external_dirs: Tuple[Path, ...] = ()
        dirs: List[Path] = []
        for item in allow_external:
            normalized = item.strip()
            if not normalized:
                continue
            if normalized.endswith("/"):
                dirs.append((self.root / normalized.rstrip("/")).resolve())
            else:
                self.allowed_external_files.add((self.root / normalized).resolve())
        self.allowed_external_dirs = tuple(dirs)

    def relative(self, path: Path) -> str:
        try:
            return path.resolve().relative_to(self.root).as_posix()
        except ValueError:
            return path.as_posix()

    def is_root_document(self, path: Path) -> bool:
        return path in self.root_documents

    def governance_artifacts(self) -> List[Path]:
        """All root, extra, and project-rules governance files (targets and reachability)."""
        found = [path for path in self.root_documents if path.is_file()]
        found += [path for path in self.extra_sources if path.is_file()]
        if self.rules.is_dir():
            found += sorted(
                path
                for path in self.rules.rglob("*")
                if path.is_file() and path.suffix in GOVERNANCE_SUFFIXES
            )
        return found

    def prose_sources(self) -> List[Path]:
        """Markdown governance files scanned for outbound references."""
        found = [path for path in self.root_documents if path.is_file()]
        found += [path for path in self.extra_sources if path.is_file()]
        if self.rules.is_dir():
            contracts_root = self.contracts.resolve()
            found += sorted(
                path
                for path in self.rules.rglob("*")
                if path.is_file()
                and path.suffix.lower() in DOC_SUFFIXES
                and not _is_inside(path.resolve(), contracts_root)
            )
        return found


def _line(content: str, offset: int) -> int:
    return content[:offset].count("\n") + 1


def _blank_line(line: str) -> str:
    if line.endswith("\r\n"):
        return " " * (len(line) - 2) + "\r\n"
    if line.endswith("\n"):
        return " " * (len(line) - 1) + "\n"
    return " " * len(line)


def _strip_fenced_code_blocks(content: str) -> str:
    """Replace Markdown fenced code blocks with spaces while preserving line numbers."""
    lines = content.splitlines(keepends=True)
    out: List[str] = []
    fence_char: Optional[str] = None
    fence_len = 0
    for line in lines:
        stripped = line.lstrip(" ")
        indent = len(line) - len(stripped)
        if fence_char is None:
            if indent <= 3 and (stripped.startswith("```") or stripped.startswith("~~~")):
                ch = stripped[0]
                run = len(stripped) - len(stripped.lstrip(ch))
                rest = stripped[run:]
                if ch == "~" or "`" not in rest:
                    fence_char = ch
                    fence_len = run
                    out.append(_blank_line(line))
                    continue
            out.append(line)
        else:
            if (
                indent <= 3
                and stripped.startswith(fence_char * fence_len)
                and stripped.rstrip("\r\n").lstrip(fence_char).strip() == ""
            ):
                fence_char = None
                fence_len = 0
            out.append(_blank_line(line))
    return "".join(out)


def _is_inside(path: Path, base: Path) -> bool:
    try:
        path.relative_to(base)
    except ValueError:
        return False
    return True


def _has_pattern(reference: str) -> bool:
    return any(marker in reference for marker in PATTERN_MARKERS)


def _is_doc_reference(reference: str) -> bool:
    return Path(reference).suffix.lower() in DOC_SUFFIXES


def _references(content: str, include_bare_globs: bool = True) -> List[Tuple[str, int, bool]]:
    # Strip fenced code blocks and URLs keeping offsets, so line numbers stay true.
    content = _strip_fenced_code_blocks(content)
    content = URL_RE.sub(lambda match: " " * len(match.group(0)), content)
    references: Dict[Tuple[str, int], bool] = {}
    protected: List[Tuple[int, int]] = []

    def _record(reference: str, line_no: int, is_link: bool) -> None:
        key = (reference, line_no)
        references[key] = references.get(key, False) or is_link

    for match in LINK_PATH_RE.finditer(content):
        reference = match.group("path").split("#", 1)[0].strip()
        _record(reference, _line(content, match.start("path")), True)
        protected.append(match.span())

    rich = [INLINE_PATH_RE]
    if include_bare_globs:
        rich.append(INLINE_GLOB_RE)
    for pattern in rich:
        for match in pattern.finditer(content):
            if any(match.start() >= start and match.end() <= end for start, end in protected):
                continue
            reference = match.group("path").split("#", 1)[0].strip()
            _record(reference, _line(content, match.start("path")), False)
            protected.append(match.span())

    raw = [RAW_PATH_RE]
    if include_bare_globs:
        raw.append(RAW_GLOB_RE)
    for pattern in raw:
        for match in pattern.finditer(content):
            if any(match.start() >= start and match.end() <= end for start, end in protected):
                continue
            reference = match.group("path").split("#", 1)[0].strip()
            if pattern is RAW_GLOB_RE and not _has_pattern(reference):
                continue
            _record(reference, _line(content, match.start("path")), False)

    return [(ref, line_no, is_link) for (ref, line_no), is_link in references.items()]


def _anchored_to_root(reference: str) -> bool:
    return reference.startswith(ROOT_ANCHORED_PREFIXES)


def _targets_project_rules_text(reference: str) -> bool:
    return reference.startswith("project-rules/") or reference.startswith(RULES_SUBDIR_PREFIXES)


def _resolve(
    project: Project,
    source: Path,
    reference: str,
    by_name: Dict[str, List[Path]],
) -> Tuple[Optional[Path], Optional[str]]:
    if _anchored_to_root(reference):
        return (project.root / reference).resolve(), None
    if "/" not in reference:
        matches = by_name.get(reference, [])
        if len(matches) == 1:
            return matches[0].resolve(), None
        if len(matches) > 1:
            return None, f"{reference} is ambiguous"
        for candidate in (source.parent / reference, project.root / reference):
            if candidate.exists():
                return candidate.resolve(), None
        return None, f"{reference} does not exist"
    if reference.startswith(("./", "../")):
        return (source.parent / reference).resolve(), None
    beside = (source.parent / reference).resolve()
    if beside.exists():
        return beside, None
    relative = reference.lstrip("/")
    for candidate in (project.rules / relative, project.root / relative):
        if candidate.exists():
            return candidate.resolve(), None
    if reference.startswith(RULES_SUBDIR_PREFIXES):
        return (project.rules / relative).resolve(), None
    return (project.root / relative).resolve(), None


def _pattern_base(project: Project, source: Path, reference: str) -> Path:
    prefix: List[str] = []
    for part in Path(reference).parts:
        if _has_pattern(part):
            break
        prefix.append(part)
    base = Path(*prefix) if prefix else Path()
    if _anchored_to_root(reference):
        return (project.root / base).resolve()
    if reference.startswith(("./", "../")):
        return (source.parent / base).resolve()
    if prefix and prefix[0] in ("index", "rules", "reference", "contracts"):
        return (project.rules / base).resolve()
    beside = (source.parent / base).resolve()
    if prefix and beside.exists() and _is_inside(beside, project.rules.resolve()):
        return beside
    return (project.root / base).resolve()


def _is_system_path(project: Project, reference: str) -> bool:
    """Absolute or home paths whose first segment is not a repository entry (`/tmp/...`, `~/...`)."""
    if not reference.startswith(("/", "~")):
        return False
    parts = Path(reference.lstrip("/~")).parts
    return not parts or not (project.root / parts[0]).exists()


def _allowed_from_root(project: Project, source: Path, target: Path) -> bool:
    if not project.is_root_document(source):
        return False
    return _is_inside(target, project.root)


def _is_allowed_vault_path(project: Project, target: Path) -> bool:
    for vault_name in VAULT_ROOT_NAMES:
        vault_root = (project.root / vault_name).resolve()
        if not _is_inside(target, vault_root):
            continue
        for parts in VAULT_ALLOWED_SUBPATHS:
            allowed_target = vault_root.joinpath(*parts)
            if target == allowed_target or _is_inside(target, allowed_target):
                return True
    return False


def _is_allowed_external(project: Project, target: Path) -> bool:
    if target in project.allowed_external_files:
        return True
    return any(_is_inside(target, allowed_dir) for allowed_dir in project.allowed_external_dirs)


def _is_extension_fragment(project: Project, reference: str, by_name: Dict[str, List[Path]]) -> bool:
    """Bare suffix snippets like `.example.json` or `.pt-BR.md` are not file references."""
    if "/" in reference or not reference.startswith(".") or reference.count(".") < 2:
        return False
    if reference in by_name:
        return False
    return not (project.root / reference).exists()


def _is_relevant_pattern(project: Project, source: Path, reference: str) -> bool:
    """Only patterns targeting project-rules/ or Markdown docs are governance patterns."""
    if _targets_project_rules_text(reference):
        return True
    base = _pattern_base(project, source, reference)
    if _is_inside(base, project.rules.resolve()):
        return True
    return _is_doc_reference(reference)


def _is_relevant_non_doc(
    project: Project,
    source: Path,
    reference: str,
    by_name: Dict[str, List[Path]],
    rules_root: Path,
) -> bool:
    """Non-Markdown (.json/.yaml/.yml) refs are checked only when targeting project-rules/ or in indexes."""
    if _is_inside(source.resolve(), (project.rules / "index").resolve()):
        return True
    if _targets_project_rules_text(reference):
        return True
    if "/" not in reference and reference in by_name:
        return True
    if reference.startswith(("./", "../")):
        return _is_inside((source.parent / reference).resolve(), rules_root)
    return False


def _extract_triage_types(agents_content: str) -> Set[str]:
    cleaned = _strip_fenced_code_blocks(agents_content)
    heading = TRIAGE_HEADING_RE.search(cleaned)
    if heading is not None:
        after = cleaned[heading.end() :]
        next_heading = ANY_HEADING_RE.search(after)
        section = after[: next_heading.start()] if next_heading is not None else after
        return set(TYPE_ROW_RE.findall(section))

    # Fallback for minimal AGENTS.md without a Triage/Triagem heading: first table with type rows.
    collected: Set[str] = set()
    in_table = False
    for line in cleaned.splitlines():
        if line.lstrip().startswith("|"):
            match = TYPE_ROW_RE.match(line)
            if match is not None:
                collected.add(match.group("type"))
                in_table = True
            elif in_table:
                continue
        elif in_table:
            break
    return collected


def _expand_rules_pattern(project: Project, source: Path, reference: str) -> List[Path]:
    rules_root = project.rules.resolve()
    base = _pattern_base(project, source, reference)
    if not _is_inside(base, rules_root):
        return []
    glob_pattern = PLACEHOLDER_TOKEN_RE.sub("*", reference)
    if _anchored_to_root(glob_pattern):
        anchor = project.root
        rel_pattern = glob_pattern
    elif glob_pattern.startswith(("./", "../")):
        # Resolve relative to source.parent using normalized path under project.root when possible.
        anchor = source.parent
        rel_pattern = glob_pattern
    elif glob_pattern.startswith(RULES_SUBDIR_PREFIXES):
        anchor = project.rules
        rel_pattern = glob_pattern
    else:
        anchor = project.root
        rel_pattern = glob_pattern
    try:
        matches = list(anchor.glob(rel_pattern))
    except (ValueError, NotImplementedError):
        return []
    return [item.resolve() for item in matches if item.is_file() and _is_inside(item.resolve(), rules_root)]


def scan_root_contract(project: Project) -> List[Violation]:
    violations: List[Violation] = []
    agents, claude = project.root_documents
    if not agents.is_file():
        violations.append(Violation("AGENTS.md", 1, "missing_root_contract", "AGENTS.md does not exist"))
    else:
        content = agents.read_text(encoding="utf-8")
        for match in SYNTHESIS_PLACEHOLDER_RE.finditer(content):
            violations.append(
                Violation(
                    "AGENTS.md",
                    _line(content, match.start()),
                    "unfilled_placeholder",
                    f"AGENTS.md still contains synthesis placeholder {match.group(0)!r}",
                )
            )
        obsolete = OBSOLETE_STOP_RE.search(content)
        if obsolete is not None:
            violations.append(
                Violation(
                    "AGENTS.md",
                    _line(content, obsolete.start()),
                    "obsolete_agents_protocol",
                    "AGENTS.md uses obsolete mandatory-stop protocol; upgrade fixed sections from templates/AGENTS.md.template",
                )
            )
        elif V11_HARD_BOUNDARY_RE.search(content) is None:
            violations.append(
                Violation(
                    "AGENTS.md",
                    1,
                    "obsolete_agents_protocol",
                    "AGENTS.md is missing the hard-boundary stop block ('STOP: HARD BOUNDARY' or 'PARADA: LIMITE INTRANSPONIVEL')",
                )
            )
        if V11_NO_ESCAPE_HATCH_RE.search(content) is None:
            violations.append(
                Violation(
                    "AGENTS.md",
                    1,
                    "obsolete_agents_protocol",
                    "AGENTS.md is missing the no-escape-hatches clause ('TODO'/'FIXME') from templates/AGENTS.md.template",
                )
            )
        if "git config user.email" not in content:
            violations.append(
                Violation(
                    "AGENTS.md",
                    1,
                    "obsolete_agents_protocol",
                    "AGENTS.md is missing the commit-identity universal rule ('git config user.email') from templates/AGENTS.md.template",
                )
            )
        if "_app-vault/INDEX.md" not in content and ".app-vault/INDEX.md" not in content:
            violations.append(
                Violation(
                    "AGENTS.md",
                    1,
                    "missing_root_anchor",
                    "AGENTS.md must anchor the vault map ('_app-vault/INDEX.md')",
                )
            )
        if ".app-work/INDEX.md" not in content:
            violations.append(
                Violation(
                    "AGENTS.md",
                    1,
                    "missing_root_anchor",
                    "AGENTS.md must anchor the process map ('.app-work/INDEX.md')",
                )
            )
        has_decisions = any(
            (project.root / vault_name / "docs" / "decisions").is_dir()
            for vault_name in VAULT_ROOT_NAMES
        )
        if has_decisions and not any(
            f"{vault_name}/docs/TEMPLATES/DECISION_PROTOCOL.md" in content
            for vault_name in VAULT_ROOT_NAMES
        ):
            violations.append(
                Violation(
                    "AGENTS.md",
                    1,
                    "missing_root_anchor",
                    "AGENTS.md must anchor '_app-vault/docs/TEMPLATES/DECISION_PROTOCOL.md' when vault decisions exist",
                )
            )

    if claude.is_symlink():
        if Path(claude.readlink()) != Path("AGENTS.md"):
            violations.append(
                Violation(
                    "CLAUDE.md",
                    1,
                    "invalid_claude_symlink",
                    "CLAUDE.md must be a relative symlink to AGENTS.md or contain '@AGENTS.md'",
                )
            )
    elif not claude.is_file():
        violations.append(Violation("CLAUDE.md", 1, "missing_claude_contract", "CLAUDE.md does not exist"))
    elif claude.read_text(encoding="utf-8").strip() != "@AGENTS.md":
        violations.append(
            Violation(
                "CLAUDE.md",
                1,
                "invalid_claude_content",
                "CLAUDE.md must contain only '@AGENTS.md' or be a symlink to AGENTS.md",
            )
        )
    return violations


def scan_indexes(project: Project) -> List[Violation]:
    index_root = project.rules / "index"
    if not index_root.is_dir():
        return [
            Violation(
                "project-rules/index",
                1,
                "missing_index_directory",
                "project-rules/index/ does not exist",
            )
        ]
    actual = {path.stem for path in index_root.glob("*.md")}
    if not actual:
        return [Violation("project-rules/index", 1, "missing_index_directory", "project-rules/index/ has no index")]
    agents = project.root_documents[0]
    if not agents.is_file():
        return []
    declared = _extract_triage_types(agents.read_text(encoding="utf-8"))
    if not declared:
        return []
    violations = [
        Violation(
            f"project-rules/index/{name}.md",
            1,
            "missing_required_index",
            f"AGENTS.md declares type `{name}` without an index",
        )
        for name in sorted(declared - actual)
    ]
    violations += [
        Violation(
            f"project-rules/index/{name}.md",
            1,
            "unexpected_index",
            "index without a matching type in the AGENTS.md triage table",
        )
        for name in sorted(actual - declared)
    ]
    return violations


def scan_dependencies(
    project: Project,
    prose_sources: List[Path],
    artifacts: List[Path],
) -> List[Violation]:
    by_name: Dict[str, List[Path]] = {}
    for path in artifacts:
        by_name.setdefault(path.name, []).append(path)
    rules_root = project.rules.resolve()
    index_root = (project.rules / "index").resolve()
    root_documents = {path.resolve() for path in project.root_documents}
    violations: List[Violation] = []

    for source in prose_sources:
        if _is_inside(source.resolve(), project.contracts.resolve()):
            continue
        content = source.read_text(encoding="utf-8")
        lines = content.splitlines()
        where = project.relative(source)
        in_index = _is_inside(source.resolve(), index_root)
        for reference, position, is_link in _references(content, include_bare_globs=source.suffix.lower() == ".md"):
            if _is_system_path(project, reference):
                continue
            if "/" not in reference and reference in BARE_CONVENTIONAL_NAMES and not is_link and not in_index:
                continue
            if not is_link and _is_extension_fragment(project, reference, by_name):
                continue
            # Bare artifact names in prose are not repository paths; explicit
            # links, index entries, and names following governance conventions remain references.
            if (
                "/" not in reference
                and _is_doc_reference(reference)
                and not is_link
                and not in_index
                and not re.search(r"_(?:rules|map|reference|index)\.md$", reference, re.IGNORECASE)
            ):
                continue
            if _has_pattern(reference):
                if not _is_relevant_pattern(project, source, reference):
                    continue
                base = _pattern_base(project, source, reference)
                # A placeholder passed to a named function describes its data,
                # not a repository dependency.
                if (
                    not is_link
                    and not in_index
                    and not _anchored_to_root(reference)
                    and not reference.startswith(("./", "../"))
                    and re.search(r"<[^>/]+>", reference)
                ):
                    line = lines[position - 1]
                    arguments = {
                        match.start("argument")
                        for match in re.finditer(
                            r"`[^`\n]*[:.][A-Za-z_]\w*`\s*\(\s*`(?P<argument>"
                            + re.escape(reference)
                            + r")`\s*\)",
                            line,
                        )
                    }
                    occurrences = {match.start() for match in re.finditer(re.escape(reference), line)}
                    if occurrences and occurrences <= arguments:
                        continue
                allowed_pattern = (
                    _is_inside(base, rules_root)
                    or _allowed_from_root(project, source, base)
                    or _is_allowed_vault_path(project, base)
                    or _is_allowed_external(project, base)
                )
                if not allowed_pattern:
                    violations.append(
                        Violation(
                            where,
                            position,
                            "external_governance_pattern",
                            f"{reference} points a pattern outside project-rules/",
                        )
                    )
                continue
            if not _is_doc_reference(reference) and not _is_relevant_non_doc(
                project, source, reference, by_name, rules_root
            ):
                continue
            resolved, error = _resolve(project, source, reference, by_name)
            if error is not None or resolved is None:
                violations.append(Violation(where, position, "missing_governance_reference", error or reference))
                continue
            allowed = (
                resolved in root_documents
                or _is_inside(resolved, rules_root)
                or _allowed_from_root(project, source, resolved)
                or _is_allowed_vault_path(project, resolved)
                or _is_allowed_external(project, resolved)
            )
            if not allowed:
                violations.append(
                    Violation(
                        where,
                        position,
                        "external_governance_dependency",
                        f"{reference} points outside project-rules/",
                    )
                )
            elif not resolved.exists():
                violations.append(
                    Violation(where, position, "missing_governance_reference", f"{reference} does not exist")
                )
    return violations


def scan_reachability(project: Project, artifacts: List[Path]) -> List[Violation]:
    index_root = project.rules / "index"
    if not index_root.is_dir():
        return []
    by_name: Dict[str, List[Path]] = {}
    for path in artifacts:
        by_name.setdefault(path.name, []).append(path)
    rules_root = project.rules.resolve()
    reached: Set[Path] = set()
    for index_path in sorted(index_root.glob("*.md")):
        content = index_path.read_text(encoding="utf-8")
        for reference, _, _ in _references(content):
            if _has_pattern(reference):
                for matched in _expand_rules_pattern(project, index_path, reference):
                    reached.add(matched)
                continue
            resolved, _ = _resolve(project, index_path, reference, by_name)
            if resolved is not None and _is_inside(resolved, rules_root):
                reached.add(resolved)
    violations: List[Violation] = []
    for folder in ("rules", "reference", "contracts"):
        folder_path = project.rules / folder
        if not folder_path.is_dir():
            continue
        for target in sorted(folder_path.rglob("*")):
            if (
                target.is_file()
                and target.suffix in GOVERNANCE_SUFFIXES
                and target.resolve() not in reached
            ):
                violations.append(
                    Violation(
                        project.relative(target),
                        1,
                        "not_reachable_from_index",
                        "file is not triggered by any project-rules/index/*.md",
                    )
                )
    return violations


def _vault_text(path: Path) -> str:
    content = _strip_fenced_code_blocks(path.read_text(encoding="utf-8-sig"))
    return re.sub(r"<!--.*?-->", "", content, flags=re.DOTALL)


def scan_vault_index(project: Project) -> List[Violation]:
    vault = project.root / "_app-vault"
    index = vault / "INDEX.md"
    decisions = vault / "docs" / "decisions"
    if not index.is_file():
        print("vault index: skipped (missing _app-vault/INDEX.md)")
        return []
    aliases = {"Domínios": "Domains", "Features válidas": "Valid features", "Por feature": "By feature"}
    sections = {}
    for part in re.split(r"(?m)^##[ \t]+", _vault_text(index))[1:]:
        title, _, body = part.partition("\n")
        name = aliases.get(title.strip(), title.strip())
        sections.setdefault(name, []).append(body)
    required = ("Domains", "Valid features", "By feature")
    if not any(name in sections for name in required):
        print("vault index: skipped (legacy headings)")
        return []

    violations: List[Violation] = []

    def fail(kind: str, message: str) -> None:
        violations.append(Violation(project.relative(index), 1, "invalid_vault_" + kind, message))

    for name in required:
        if len(sections.get(name, [])) != 1:
            fail("index", f"expected one ## {name}")
    if violations:
        return violations
    if list(sections).index("Valid features") > list(sections).index("By feature"):
        fail("feature", "Valid features must precede By feature")

    if not decisions.is_dir():
        print("vault index: skipped (missing docs/decisions/)")
        return violations
    files = {path.stem: path for path in decisions.glob("*.md") if path.is_file()}
    pointers = []
    for link in re.findall(r"\]\(([^)\n]+)\)", sections["Domains"][0]):
        match = re.fullmatch(r"(?:\./)?docs/decisions/([^/]+)\.md", link.strip())
        if not match:
            fail("domains", f"unexpected pointer {link}")
            continue
        pointers.append(match[1])
    for name in sorted(set(files) | set(pointers)):
        if name not in files or pointers.count(name) != 1:
            fail("domains", f"{name}: expected {int(name in files)} pointer(s), found {pointers.count(name)}")

    slug = r"[a-z0-9]+(?:-[a-z0-9]+)*"
    vocabulary = sections["Valid features"][0].replace("`", "").strip()
    if not files and vocabulary in ("(none)", "(nenhuma)"):
        vocabulary = ""
    tags = [item.strip() for item in re.split(r"[,\n]", vocabulary) if item.strip()]
    if any(not re.fullmatch(slug, tag) for tag in tags) or len(tags) != len(set(tags)):
        fail("feature", "expected distinct kebab-case tags in Valid features")

    expected: Dict[str, Set[str]] = {}
    skipped = set()
    for name, path in sorted(files.items()):
        header = re.split(r"(?m)^##", _vault_text(path), maxsplit=1)[0]
        fields = re.findall(r"(?m)^(?:Affects|Afeta):[ \t]*(.*)$", header)
        if not fields:
            skipped.add(name)
            print(f"vault index: skipped {name} (missing Affects/Afeta)")
            continue
        if len(fields) != 1 or not re.fullmatch(r"\[.*\]", fields[0].strip()):
            fail("feature", f"{name}: expected one Affects: [tag, ...] field")
            continue
        raw = fields[0].strip()[1:-1].strip()
        for item in raw.split(",") if raw else []:
            tag = item.strip().strip("`")
            if tag not in tags:
                fail("feature", f"{name}: {tag!r} outside Valid features")
            expected.setdefault(tag, set()).add(name)

    actual: Dict[str, Set[str]] = {}
    for line in sections["By feature"][0].splitlines():
        if not line.strip():
            continue
        match = re.fullmatch(r"[-*]\s+(\S+)\s*(?:→|->)\s*(.+)", line.strip().replace("`", ""))
        if not match:
            fail("reverse", f"invalid By feature row: {line}")
            continue
        tag, targets = match.groups()
        names = [item.strip() for item in targets.split(",")]
        if tag in actual or len(names) != len(set(names)) or tag not in tags:
            fail("reverse", f"{tag}: duplicate row, duplicate domain or undeclared tag")
        actual.setdefault(tag, set()).update(names)
    for tag in sorted(expected.keys() | actual.keys()):
        wanted = expected.get(tag, set())
        found = actual.get(tag, set()) - skipped
        if wanted != found:
            fail("reverse", f"{tag}: expected {sorted(wanted)}, found {sorted(found)}")
    if not violations:
        print("vault index: checked (partial)" if skipped else "vault index: checked")
    return violations


def check_coverage_map(root: Path, relative_map: str) -> int:
    """Compare only the explicitly selected run, independently of staging completeness."""
    fragments = root / ".hephaestus/manifests/fragments.json"
    coverage = root / relative_map
    if not _is_inside(coverage.resolve(), root.resolve()):
        print("[invalid_coverage_map] map outside repository")
        return 1
    for path in (fragments, coverage):
        if not path.is_file():
            print(f"coverage map: skipped (missing {path.name})")
            return 0
    try:
        source = json.loads(fragments.read_text(encoding="utf-8-sig"))
        mapping = json.loads(coverage.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        print(f"[invalid_coverage_map] {error}")
        return 1
    entries = mapping.get("coverageEntries") if isinstance(mapping, dict) else None
    if not isinstance(source, list) or not isinstance(entries, list):
        print("coverage map: skipped (legacy manifest format)")
        return 0

    counts = []
    for label, rows in (("fragments", source), ("coverageEntries", entries)):
        ids = Counter()
        for pos, row in enumerate(rows):
            token = row.get("fragmentId") if isinstance(row, dict) else None
            if not isinstance(token, str) or not token.strip():
                print(f"[invalid_coverage_map] {label}[{pos}]: missing fragmentId")
                return 1
            ids[token] += 1
        counts.append(ids)
    expected, actual = counts
    errors = []
    for name in sorted(expected.keys() | actual.keys()):
        if expected[name] > 1 or actual[name] > 1:
            errors.append(f"duplicate fragment {name}")
        if name not in actual:
            errors.append(f"missing fragment {name}")
        if name not in expected:
            errors.append(f"unknown fragment {name}")
    if errors:
        for error in errors:
            print(f"[invalid_coverage_map] {error}")
        return 1
    print(f"coverage map: checked ({len(expected)} fragments)")
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--root",
        default=".",
        help="repository root holding AGENTS.md and project-rules/ (default: current directory)",
    )
    parser.add_argument(
        "--extra-source",
        action="append",
        default=[],
        metavar="PATH",
        help="extra governance file, relative to the root, checked like a project rule (repeatable)",
    )
    parser.add_argument(
        "--allow-external",
        action="append",
        default=[],
        metavar="PATH",
        help=(
            "verified location pointer outside project-rules/, relative to the root "
            "(file path or directory prefix ending in '/'; repeatable)"
        ),
    )
    parser.add_argument(
        "--coverage-map",
        metavar="PATH",
        help="check only this run's coverage map against .hephaestus/manifests/fragments.json",
    )
    args = parser.parse_args(argv)
    if args.coverage_map:
        return check_coverage_map(Path(args.root), args.coverage_map)
    project = Project(Path(args.root), args.extra_source, args.allow_external)

    violations = scan_root_contract(project)
    violations += scan_vault_index(project)
    if not project.rules.is_dir():
        violations.append(Violation("project-rules", 1, "missing_project_rules", "project-rules/ does not exist"))
    else:
        artifacts = project.governance_artifacts()
        prose_sources = project.prose_sources()
        violations += scan_indexes(project)
        violations += scan_dependencies(project, prose_sources, artifacts)
        violations += scan_reachability(project, artifacts)

    if violations:
        for item in violations:
            print(f"{item.path}:{item.line}: [{item.rule}] {item.detail}")
        print(f"\nProject rules: {len(violations)} violation(s).")
        return 1

    print(
        f"Project rules: {len(project.governance_artifacts())} governance files checked; "
        "zero external dependency; graph reachable."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
