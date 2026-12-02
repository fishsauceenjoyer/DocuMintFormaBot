"""Repository Map generator for DocuMintFormaBot.

Analyses the project structure using static analysis (Python AST) and
produces three artefacts in ``.project-map/``:

* ``PROJECT_TREE.md``      — hierarchical directory tree with component purposes
* ``PROJECT_SYMBOLS.md``   — per-module classes, functions, signatures, docstrings
* ``project_map.json``     — structured machine-readable version of the map

The generator is designed for external LLM agents that need a compact,
up-to-date overview of the repository without reading every source file.

Usage::

    uv run python scripts/generate_project_map.py

The script never executes project code, never contacts external APIs, and
never writes secrets or ``.env`` contents into the generated artefacts.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import sys
from pathlib import Path
from typing import Any, Optional

ROOT = Path(__file__).resolve().parent.parent
MAP_DIR = ROOT / ".project-map"

# Directories that are never scanned, regardless of .gitignore.
SKIP_DIRS: set[str] = {
    ".git",
    "__pycache__",
    ".venv",
    "venv",
    ".env",
    "env",
    "node_modules",
    "build",
    "dist",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".tox",
    "htmlcov",
    "allure-results",
    ".idea",
    ".vscode",
    ".project-map",
}

# File extensions that are treated as text for the directory tree.
TEXT_EXTENSIONS: set[str] = {
    ".py",
    ".md",
    ".json",
    ".yaml",
    ".yml",
    ".toml",
    ".cfg",
    ".ini",
    ".txt",
    ".html",
    ".css",
    ".js",
    ".ts",
    ".dockerfile",
    ".env.example",
    ".gitignore",
}

# Secret-like filenames that must never be scanned for symbols or included
# with contents. They may still appear in the tree as plain entries.
SECRET_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"\.env(?:\.[^.]+)?$", re.IGNORECASE),
    re.compile(r"secrets?\.(?:py|json|yaml|yml|toml|ini|cfg)$", re.IGNORECASE),
    re.compile(r"\.(?:key|pem|crt|pfx|p12)$", re.IGNORECASE),
]


class MapError(Exception):
    """Fatal error during map generation."""


# ---------------------------------------------------------------------------
# .gitignore handling (minimal, dependency-free)
# ---------------------------------------------------------------------------


def load_gitignore_patterns(root: Path) -> list[re.Pattern[str]]:
    """Return compiled regexes for patterns found in ``.gitignore``.

    Only a subset of gitignore syntax is supported (comments, blank lines,
    trailing-slash directory markers, wildcards). This is intentionally
    lightweight — the hard-coded ``SKIP_DIRS`` covers the most important
    cases, and .gitignore is used as an additional filter.
    """
    gitignore = root / ".gitignore"
    patterns: list[re.Pattern[str]] = []
    if not gitignore.is_file():
        return patterns

    try:
        raw = gitignore.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return patterns

    for line in raw.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        negate = line.startswith("!")
        if negate:
            line = line[1:]
        is_dir = line.endswith("/")
        if is_dir:
            line = line[:-1]
        # Convert glob-ish pattern to regex.
        regex = "^" + re.escape(line).replace(r"\*", ".*").replace(r"\?", ".") + "$"
        if is_dir:
            # Match the directory name at any depth.
            regex = "(?:^|/)" + regex[1:]
        try:
            patterns.append(re.compile(regex, re.IGNORECASE))
        except re.error:
            continue
    return patterns


GITIGNORE_PATTERNS = load_gitignore_patterns(ROOT)


def is_ignored(
    rel_path: Path,
    patterns: Optional[list[re.Pattern[str]]] = None,
) -> bool:
    """Return True if *rel_path* matches any .gitignore pattern.

    ``patterns`` overrides the module-level ``GITIGNORE_PATTERNS`` so the
    function can be tested against a custom ``.gitignore`` without touching
    the real repository.
    """
    posix = rel_path.as_posix()
    active = patterns if patterns is not None else GITIGNORE_PATTERNS
    for pat in active:
        if pat.search(posix):
            return True
    return False


def is_secret(path: Path) -> bool:
    """Return True if *path* looks like a secret/config-with-keys file.

    ``.env.example`` is a public template, not a real secret, so it is
    intentionally excluded here.
    """
    name = path.name.lower()
    if name == ".env.example":
        return False
    return any(p.search(name) for p in SECRET_PATTERNS)


def is_binary(path: Path) -> bool:
    """Quick binary detection: NUL byte in the first 8 KiB."""
    try:
        with path.open("rb") as fh:
            chunk = fh.read(8192)
    except OSError:
        return True
    return b"\x00" in chunk


def should_scan_file(path: Path, root: Path) -> bool:
    """Decide whether a file should be included in symbol analysis."""
    if path.suffix.lower() != ".py":
        return False
    if is_secret(path):
        return False
    if is_binary(path):
        return False
    try:
        rel = path.relative_to(root)
    except ValueError:
        return False
    if is_ignored(rel):
        return False
    return True


# ---------------------------------------------------------------------------
# Extensible parser base
# ---------------------------------------------------------------------------


class Symbol:
    """A single extracted code symbol."""

    def __init__(
        self,
        name: str,
        kind: str,  # "module", "class", "function", "method", "import"
        file: str,
        line: int,
        signature: Optional[str] = None,
        docstring: Optional[str] = None,
        parent: Optional[str] = None,
    ) -> None:
        self.name = name
        self.kind = kind
        self.file = file
        self.line = line
        self.signature = signature
        self.docstring = docstring
        self.parent = parent  # enclosing class name for methods, else None

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "kind": self.kind,
            "file": self.file,
            "line": self.line,
            "signature": self.signature,
            "docstring": self.docstring,
            "parent": self.parent,
        }


class BaseParser:
    """Base class for language-specific parsers.

    Subclasses implement ``can_parse`` and ``parse`` and register themselves
    in ``PARSERS``.
    """

    extensions: tuple[str, ...] = ()

    def can_parse(self, path: Path) -> bool:
        return path.suffix.lower() in self.extensions

    def parse(self, path: Path, root: Path) -> list[Symbol]:
        raise NotImplementedError

    def rel_path(self, path: Path, root: Path) -> str:
        try:
            return path.relative_to(root).as_posix()
        except ValueError:
            return path.name


class PythonParser(BaseParser):
    """AST-based parser for Python source files."""

    extensions = (".py",)

    def parse(self, path: Path, root: Path) -> list[Symbol]:
        rel = self.rel_path(path, root)
        try:
            source = path.read_text(encoding="utf-8", errors="ignore")
        except OSError as exc:
            raise MapError(f"Cannot read {path}: {exc}") from exc

        try:
            tree = ast.parse(source, filename=str(path))
        except SyntaxError as exc:
            print(
                f"[generate_project_map] WARNING: syntax error in {rel}: {exc}",
                file=sys.stderr,
            )
            return [Symbol(rel, "module", rel, 1, docstring=None)]

        symbols: list[Symbol] = []
        module_docstring = ast.get_docstring(tree)
        symbols.append(Symbol(rel, "module", rel, 1, docstring=module_docstring))

        for node in ast.iter_child_nodes(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                continue
            elif isinstance(node, ast.ClassDef):
                symbols.extend(self._class_node(node, rel, parent=None))
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                symbols.append(
                    self._function_node(
                        node,
                        rel,
                        parent=None,
                        is_async=isinstance(node, ast.AsyncFunctionDef),
                    )
                )

        return symbols

    # -- helpers -----------------------------------------------------------

    def _class_node(
        self,
        node: ast.ClassDef,
        file: str,
        parent: Optional[str],
    ) -> list[Symbol]:
        bases = [self._annotation_str(b) for b in node.bases]
        signature = "(" + ", ".join(bases) + ")" if bases else ""
        decorator_str = " ".join(
            f"@{self._annotation_str(d)}" for d in node.decorator_list
        )
        if decorator_str:
            signature = decorator_str + "\n" + signature
        docstring = ast.get_docstring(node)
        cls_symbol = Symbol(
            name=node.name,
            kind="class",
            file=file,
            line=node.lineno,
            signature=signature,
            docstring=docstring,
            parent=parent,
        )
        result: list[Symbol] = [cls_symbol]

        for item in node.body:
            if isinstance(item, ast.ClassDef):
                result.extend(self._class_node(item, file, parent=node.name))
            elif isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                result.append(
                    self._function_node(
                        item,
                        file,
                        parent=node.name,
                        is_async=isinstance(item, ast.AsyncFunctionDef),
                        is_method=True,
                    )
                )
        return result

    def _function_node(
        self,
        node: ast.FunctionDef | ast.AsyncFunctionDef,
        file: str,
        parent: Optional[str],
        is_async: bool = False,
        is_method: bool = False,
    ) -> Symbol:
        args_parts: list[str] = []
        args = node.args

        for arg in args.posonlyargs:
            args_parts.append(self._arg_str(arg))
        if args.posonlyargs:
            args_parts.append("/")

        for arg in args.args:
            args_parts.append(self._arg_str(arg))
        if args.vararg:
            args_parts.append("*" + self._arg_str(args.vararg))
        elif args.kwonlyargs:
            args_parts.append("*")
        for arg in args.kwonlyargs:
            args_parts.append(self._arg_str(arg))
        if args.kwarg:
            args_parts.append("**" + self._arg_str(args.kwarg))

        arg_text = ", ".join(args_parts)
        returns = self._annotation_str(node.returns) if node.returns else None
        async_prefix = "async " if is_async else ""
        signature = f"{async_prefix}{node.name}({arg_text})"
        if returns:
            signature += f" -> {returns}"

        decorator_str = " ".join(
            f"@{self._annotation_str(d)}" for d in node.decorator_list
        )
        if decorator_str:
            signature = decorator_str + "\n" + signature

        docstring = ast.get_docstring(node)
        kind = "method" if is_method else "function"
        return Symbol(
            name=node.name,
            kind=kind,
            file=file,
            line=node.lineno,
            signature=signature,
            docstring=docstring,
            parent=parent,
        )

    @staticmethod
    def _arg_str(arg: ast.arg) -> str:
        name = arg.arg
        if arg.annotation:
            return f"{name}: {PythonParser._annotation_str(arg.annotation)}"
        return name

    @staticmethod
    def _annotation_str(node: Optional[ast.AST]) -> str:
        if node is None:
            return ""
        if isinstance(node, ast.Name):
            return node.id
        if isinstance(node, ast.Constant):
            return repr(node.value)
        if isinstance(node, ast.Attribute):
            return f"{PythonParser._annotation_str(node.value)}.{node.attr}"
        if isinstance(node, ast.Subscript):
            return f"{PythonParser._annotation_str(node.value)}[{PythonParser._annotation_str(node.slice)}]"
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
            return f"{PythonParser._annotation_str(node.left)} | {PythonParser._annotation_str(node.right)}"
        if isinstance(node, ast.Tuple):
            return (
                "("
                + ", ".join(PythonParser._annotation_str(e) for e in node.elts)
                + ")"
            )
        if isinstance(node, ast.Call):
            return f"{PythonParser._annotation_str(node.func)}()"
        # ast.Index was removed in Python 3.9; subscript.value is used directly.
        return "Any"

    def _import_statement(self, node: ast.Import | ast.ImportFrom) -> str:
        if isinstance(node, ast.Import):
            return "import " + ", ".join(alias.name for alias in node.names)
        module = node.module or ""
        names = ", ".join(alias.name for alias in node.names)
        level = ".." * (node.level - 1) if node.level > 0 else ""
        prefix = level + module
        if node.level > 0 and module:
            prefix = "." + prefix
        elif node.level > 0:
            prefix = "."
        return f"from {prefix} import {names}"


# Parser registry — extensible: add new languages by subclassing BaseParser
# and appending an instance here.
PARSERS: list[BaseParser] = [PythonParser()]


def parser_for(path: Path) -> Optional[BaseParser]:
    for parser in PARSERS:
        if parser.can_parse(path):
            return parser
    return None


# ---------------------------------------------------------------------------
# Directory tree
# ---------------------------------------------------------------------------

COMPONENT_PURPOSES: dict[str, str] = {
    "main.py": "Application entry point — validates config, registers routers, starts polling.",
    "config_runtime.py": "Runtime configuration from environment variables (BOT_TOKEN, ROUTING, DATABASE_URL, …).",
    "config/loader.py": "YAML-based business configuration loader (pydantic models, singleton).",
    "data/business_config.py": "Backward-compatible re-export of business constants from YAML config.",
    "db/models.py": "SQLAlchemy models: User, DocumentType, Order, OrderItem.",
    "db/crud.py": "Async CRUD layer and database initialization (init_db).",
    "fsm/states.py": "aiogram FSM state groups: OrderState, AdminState.",
    "handlers/start.py": "/start, /menu, document choice, contact-manager handlers.",
    "handlers/order.py": "Main order FSM flow — fields, delivery, payment, checkout.",
    "handlers/fast_order.py": "Fast order for repeat customers (free-form message to manager).",
    "handlers/admin.py": "Manager/admin commands: /send_doc, /track, /orders, /stats.",
    "keyboards/buttons.py": "Inline keyboard builders for all bot menus.",
    "templates/fields.py": "Field definition used by document templates.",
    "templates/documents.py": "Thin wrapper over data/business_config helpers.",
    "services/pricing.py": "Order pricing helpers — currency symbol, document price, delivery.",
    "utils/auth.py": "Admin-only decorator and username check.",
    "utils/i18n.py": "Internationalisation manager (JSON locales).",
    "utils/middleware.py": "RegistrationMiddleware and LoggingMiddleware.",
    "utils/router.py": "Telegram delivery helpers for manager/client messages.",
    "utils/polling_retry.py": "Resilient polling wrapper with retry on Telegram network errors.",
    "utils/sanitizer.py": "Markdown escaping and truncation for user-supplied text.",
    "utils/validation.py": "Field value validation and malicious-pattern detection.",
    "locales/en.json": "English translations.",
    "locales/ru.json": "Russian translations.",
    "locales/uk.json": "Ukrainian translations.",
    "Dockerfile": "Multi-stage Docker build.",
    "docker-compose.yml": "Bot + optional Redis service definition.",
    ".env.example": "Environment variable template.",
    "pyproject.toml": "Project metadata, dependencies, and tool configuration.",
}


def purpose_for(rel: str) -> str:
    """Return a short human purpose line for a known component, else empty."""
    return COMPONENT_PURPOSES.get(rel, "")


def build_tree(root: Path) -> str:
    """Build the Markdown directory tree."""
    lines: list[str] = [f"# {root.name} — Project Tree", ""]
    lines.append(
        "Auto-generated by `scripts/generate_project_map.py`. Do not edit by hand."
    )
    lines.append("")
    lines.append("## Structure")
    lines.append("")

    def walk(dir_path: Path, prefix: str = "") -> None:
        try:
            entries = sorted(
                dir_path.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower())
            )
        except PermissionError:
            return

        for idx, entry in enumerate(entries):
            rel = entry.relative_to(root)
            if is_ignored(rel):
                continue
            if entry.name in SKIP_DIRS and entry.is_dir():
                continue

            is_last = idx == len(entries) - 1
            connector = "└── " if is_last else "├── "
            extension = "    " if is_last else "│   "

            if entry.is_dir():
                lines.append(f"{prefix}{connector}{entry.name}/")
                sub_lines = _collect_dir_lines(entry, prefix + extension, root)
                lines.extend(sub_lines)
            else:
                if is_secret(entry):
                    continue
                purpose = purpose_for(rel.as_posix())
                suffix = f"  # {purpose}" if purpose else ""
                lines.append(f"{prefix}{connector}{entry.name}{suffix}")

    walk(root)
    return "\n".join(lines)


def _collect_dir_lines(dir_path: Path, prefix: str, root: Path) -> list[str]:
    """Recursively collect lines for a subdirectory."""
    collected: list[str] = []
    try:
        entries = sorted(
            dir_path.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower())
        )
    except PermissionError:
        return collected

    for idx, entry in enumerate(entries):
        rel = entry.relative_to(root)
        if is_ignored(rel):
            continue
        if entry.name in SKIP_DIRS and entry.is_dir():
            continue

        is_last = idx == len(entries) - 1
        connector = "└── " if is_last else "├── "
        extension = "    " if is_last else "│   "

        if entry.is_dir():
            collected.append(f"{prefix}{connector}{entry.name}/")
            collected.extend(_collect_dir_lines(entry, prefix + extension, root))
        else:
            if is_secret(entry):
                continue
            purpose = purpose_for(rel.as_posix())
            suffix = f"  # {purpose}" if purpose else ""
            collected.append(f"{prefix}{connector}{entry.name}{suffix}")
    return collected


# ---------------------------------------------------------------------------
# Symbol extraction across all scannable files
# ---------------------------------------------------------------------------


def iter_source_files(root: Path) -> list[Path]:
    """Return all files eligible for tree inclusion (not ignored, not secret, not binary)."""
    files: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [
            d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")
        ]
        dirpath_path = Path(dirpath)
        for name in filenames:
            path = dirpath_path / name
            try:
                rel = path.relative_to(root)
            except ValueError:
                continue
            if is_ignored(rel):
                continue
            if is_secret(path):
                continue
            if is_binary(path):
                continue
            files.append(path)
    return sorted(files, key=lambda p: p.relative_to(root).as_posix().lower())


def iter_python_files(root: Path) -> list[Path]:
    """Return .py files eligible for symbol analysis."""
    return [p for p in iter_source_files(root) if p.suffix.lower() == ".py"]


def extract_symbols(root: Path) -> tuple[list[Symbol], list[dict[str, Any]]]:
    """Extract symbols and import edges from all Python files.

    Returns ``(symbols, imports)`` where ``imports`` is a list of
    ``{"from": ..., "import": ..., "file": ...}`` dicts.
    """
    symbols: list[Symbol] = []
    imports: list[dict[str, Any]] = []

    for path in iter_python_files(root):
        parser = parser_for(path)
        if parser is None:
            continue
        rel = Path(parser.rel_path(path, root)).as_posix()

        try:
            file_symbols = parser.parse(path, root)
        except MapError as exc:
            print(f"[generate_project_map] ERROR: {exc}", file=sys.stderr)
            continue

        # Re-parse the AST here to capture import edges.
        try:
            source = path.read_text(encoding="utf-8", errors="ignore")
            tree = ast.parse(source, filename=str(path))
        except (OSError, SyntaxError):
            tree = None

        if tree is not None:
            for node in ast.iter_child_nodes(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        imports.append(
                            {
                                "from": None,
                                "import": alias.name,
                                "alias": alias.asname,
                                "file": rel,
                                "line": node.lineno,
                            }
                        )
                elif isinstance(node, ast.ImportFrom):
                    module = node.module or ""
                    for alias in node.names:
                        imports.append(
                            {
                                "from": module,
                                "import": alias.name,
                                "alias": alias.asname,
                                "level": node.level,
                                "file": rel,
                                "line": node.lineno,
                            }
                        )

        symbols.extend(file_symbols)

    symbols.sort(key=lambda s: (s.file, s.line, s.name))
    imports.sort(key=lambda i: (i["file"], i["line"], i["from"] or "", i["import"]))
    return symbols, imports


# ---------------------------------------------------------------------------
# Relationships (module -> module via imports)
# ---------------------------------------------------------------------------


def build_relationships(
    imports: list[dict[str, Any]],
    python_files: list[Path],
    root: Path,
) -> list[dict[str, str]]:
    """Build module-level import relationships from resolved imports."""
    file_to_module: dict[str, str] = {}
    for path in python_files:
        rel = path.relative_to(root)
        parts = rel.with_suffix("").parts
        module = ".".join(parts)
        file_to_module[str(path)] = module

    relationships: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()

    for imp in imports:
        src_file = imp["file"]
        src_module = file_to_module.get(
            src_file, src_file.replace("/", ".").removesuffix(".py")
        )

        imported = imp["import"]
        if imp["from"]:
            imported = imp["from"] + "." + imported

        top = imported.split(".")[0]
        project_packages = {
            "handlers",
            "db",
            "fsm",
            "utils",
            "services",
            "templates",
            "config",
            "data",
            "keyboards",
        }
        if top in project_packages:
            rel_pair = (src_module, imported)
            if rel_pair not in seen:
                seen.add(rel_pair)
                relationships.append(
                    {"from": src_module, "to": imported, "type": "import"}
                )

    relationships.sort(key=lambda r: (r["from"], r["to"]))
    return relationships


# ---------------------------------------------------------------------------
# Markdown writers
# ---------------------------------------------------------------------------


def write_symbols_md(symbols: list[Symbol]) -> str:
    """Generate PROJECT_SYMBOLS.md content."""
    lines: list[str] = [
        "# Project Symbols",
        "",
        "Auto-generated by `scripts/generate_project_map.py`. Do not edit by hand.",
        "",
        "Symbols are grouped by source module. For each symbol the definition line,",
        "signature (when available) and docstring are shown.",
        "",
    ]

    # Group symbols by file.
    by_file: dict[str, list[Symbol]] = {}
    for sym in symbols:
        by_file.setdefault(sym.file, []).append(sym)

    for file in sorted(by_file):
        file_syms = by_file[file]
        module_syms = [s for s in file_syms if s.kind == "module"]
        other_syms = [s for s in file_syms if s.kind != "module"]

        lines.append(f"## `{file}`")
        lines.append("")
        if module_syms:
            ms = module_syms[0]
            if ms.docstring:
                lines.append(f"> {ms.docstring}")
                lines.append("")
        lines.append("| Symbol | Type | Line | Signature |")
        lines.append("|--------|------|------|-----------|")

        def row(sym: Symbol) -> str:
            sig = (sym.signature or "").replace("|", "\\|")
            label = sym.name
            if sym.parent:
                label = f"{sym.parent}.{sym.name}"
            return f"| `{label}` | {sym.kind} | {sym.line} | {sig} |"

        for s in other_syms:
            lines.append(row(s))
        lines.append("")

        # Docstrings detail section.
        lines.append("### Docstrings")
        lines.append("")
        for s in other_syms:
            if s.docstring:
                lines.append(f"#### `{s.name}` ({s.kind}, line {s.line})")
                lines.append("")
                lines.append(s.docstring)
                lines.append("")

    lines.append("---")
    lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# JSON writer
# ---------------------------------------------------------------------------


def write_project_map_json(
    project_name: str,
    files: list[dict[str, Any]],
    symbols: list[Symbol],
    imports: list[dict[str, Any]],
    relationships: list[dict[str, str]],
) -> dict[str, Any]:
    """Assemble the project_map.json structure."""
    return {
        "project_name": project_name,
        "files": files,
        "symbols": [s.to_dict() for s in symbols],
        "imports": imports,
        "relationships": relationships,
    }


# ---------------------------------------------------------------------------
# Main generation
# ---------------------------------------------------------------------------


MAP_FILES: tuple[str, ...] = (
    "PROJECT_TREE.md",
    "PROJECT_SYMBOLS.md",
    "project_map.json",
)


def build_map_contents(root: Path) -> dict[str, str]:
    """Build all three artefact contents in memory without writing anything.

    The output is deterministic: repeated calls with an unchanged repository
    produce byte-identical results.
    """
    # Directory tree.
    tree_md = build_tree(root)

    # Symbols + imports.
    symbols, imports = extract_symbols(root)
    symbols_md = write_symbols_md(symbols)

    # Files list + relationships for JSON.
    python_files = iter_python_files(root)
    all_files = iter_source_files(root)
    files_json: list[dict[str, Any]] = []
    for path in all_files:
        rel = path.relative_to(root).as_posix()
        files_json.append(
            {
                "path": rel,
                "is_python": path.suffix.lower() == ".py",
                "size_bytes": path.stat().st_size if path.exists() else 0,
            }
        )

    relationships = build_relationships(imports, python_files, root)

    project_map = write_project_map_json(
        project_name=root.name,
        files=files_json,
        symbols=symbols,
        imports=imports,
        relationships=relationships,
    )
    json_text = json.dumps(project_map, ensure_ascii=False, indent=2, sort_keys=False)

    return {
        "PROJECT_TREE.md": tree_md,
        "PROJECT_SYMBOLS.md": symbols_md,
        "project_map.json": json_text,
    }


def write_files(contents: dict[str, str], map_dir: Path) -> None:
    """Write every artefact in *contents* into *map_dir*."""
    for name in MAP_FILES:
        (map_dir / name).write_text(contents[name], encoding="utf-8")


def check_files(contents: dict[str, str], map_dir: Path) -> list[str]:
    """Compare *contents* with the files in *map_dir* without writing anything.

    Returns a list of human-readable problem messages (empty when everything
    is up to date).
    """
    problems: list[str] = []
    for name in MAP_FILES:
        path = map_dir / name
        if not path.is_file():
            problems.append(f"[generate_project_map] --check: {name} is missing")
            continue
        existing = path.read_text(encoding="utf-8")
        if existing != contents[name]:
            problems.append(f"[generate_project_map] --check: {name} is out of date")
    return problems


def generate(check: bool = False) -> int:
    """Run the full generation pipeline.

    When ``check`` is True nothing is written; the existing artefacts are
    compared against a fresh in-memory build and a non-zero exit code is
    returned on any discrepancy.
    """
    if not ROOT.is_dir():
        print(
            f"[generate_project_map] ERROR: project root not found: {ROOT}",
            file=sys.stderr,
        )
        return 1

    MAP_DIR.mkdir(parents=True, exist_ok=True)

    contents = build_map_contents(ROOT)

    if check:
        problems = check_files(contents, MAP_DIR)
        if problems:
            for msg in problems:
                print(msg, file=sys.stderr)
            return 1
        print("[generate_project_map] --check: all project maps are up to date.")
        return 0

    write_files(contents, MAP_DIR)
    print(
        f"Repository map generated in {MAP_DIR}: "
        f"{len(contents['project_map.json'])} bytes JSON, "
        f"{len(contents['PROJECT_SYMBOLS.md'])} bytes symbols, "
        f"{len(contents['PROJECT_TREE.md'])} bytes tree."
    )
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="generate_project_map.py",
        description="Generate the DocuMintFormaBot project map artefacts.",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify the maps are up to date without writing any files.",
    )
    args = parser.parse_args()
    sys.exit(generate(check=args.check))


if __name__ == "__main__":
    main()
