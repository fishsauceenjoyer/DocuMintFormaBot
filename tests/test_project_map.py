"""Тесты генератора карты проекта (scripts/generate_project_map.py).

Проверяются: фильтрация файлов, секреты, .gitignore, детерминированность,
корректность структуры трёх артефактов и режим ``--check``.
"""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

import pytest

GEN_PATH = Path(__file__).resolve().parents[1] / "scripts" / "generate_project_map.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("generate_project_map", GEN_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def gen_mod():
    return _load_module()


@pytest.fixture
def tmp_repo(tmp_path):
    """Временный репозиторий с исходниками, секретами и .gitignore."""
    root = tmp_path / "repo"
    utils = root / "utils"
    utils.mkdir(parents=True)
    (utils / "__init__.py").write_text(
        '"""Utils doc."""\nVERSION = "1.0"\n', encoding="utf-8"
    )
    (utils / "a.py").write_text(
        '"""Module A."""\nfrom utils.b import bar\n\n'
        "def foo(x: int) -> str:\n"
        '    """Foo docstring."""\n'
        "    return str(x)\n\n"
        "class A:\n"
        '    """Class A."""\n'
        "    def method(self, y: int = 0) -> None:\n"
        "        pass\n",
        encoding="utf-8",
    )
    (utils / "b.py").write_text(
        '"""Module B."""\nfrom utils.a import foo\n\ndef bar() -> int:\n    return 1\n',
        encoding="utf-8",
    )
    (utils / "notes.tmp").write_text("temporary notes\n", encoding="utf-8")
    (utils / "cache.pyc").write_bytes(b"\x00\x01compiled")
    (root / ".env").write_text("REAL_SECRET=xyz\n", encoding="utf-8")
    (root / "secret.env").write_text("TOKEN=abc123\n", encoding="utf-8")
    (root / ".env.example").write_text("TOKEN=your-token-here\n", encoding="utf-8")
    (root / ".gitignore").write_text(
        "__pycache__/\n*.pyc\n*.tmp\n.env\n", encoding="utf-8"
    )
    return root


def _ignore_patterns(mod, root: Path):
    return mod.load_gitignore_patterns(root)


def _build(gen_mod, root: Path):
    """Собрать содержимое артефактов для репозитория *root*."""
    gen_mod.GITIGNORE_PATTERNS = _ignore_patterns(gen_mod, root)
    return gen_mod.build_map_contents(root)


# --------------------------------------------------------------------------- #
# Секреты и фильтрация
# --------------------------------------------------------------------------- #


def test_secret_files_excluded(gen_mod, tmp_repo):
    contents = _build(gen_mod, tmp_repo)
    data = json.loads(contents["project_map.json"])
    paths = {f["path"] for f in data["files"]}

    assert ".env" not in paths
    assert "secret.env" not in paths
    # .env.example — публичный шаблон, не секрет: должен присутствовать.
    assert ".env.example" in paths
    # Секреты не попадают в символы.
    sym_files = {s["file"] for s in data["symbols"]}
    assert ".env" not in sym_files
    assert "secret.env" not in sym_files


def test_gitignore_excluded(gen_mod, tmp_repo):
    contents = _build(gen_mod, tmp_repo)
    data = json.loads(contents["project_map.json"])
    paths = {f["path"] for f in data["files"]}

    assert "utils/notes.tmp" not in paths
    assert "utils/cache.pyc" not in paths
    assert "utils/a.py" in paths
    assert "utils/b.py" in paths


def test_is_ignored_custom_patterns(gen_mod):
    pats = [re.compile(r".*\.tmp$")]
    assert gen_mod.is_ignored(Path("pkg/notes.tmp"), patterns=pats)
    assert not gen_mod.is_ignored(Path("pkg/a.py"), patterns=pats)


# --------------------------------------------------------------------------- #
# Структура символов и связей
# --------------------------------------------------------------------------- #


def test_symbols_have_required_keys(gen_mod, tmp_repo):
    contents = _build(gen_mod, tmp_repo)
    data = json.loads(contents["project_map.json"])
    required = {"name", "kind", "file", "line", "signature", "docstring", "parent"}
    for sym in data["symbols"]:
        assert required <= set(sym.keys()), sym
        assert sym["kind"] in {"module", "class", "function", "method", "import"}


def test_symbols_match_ast(gen_mod, tmp_repo):
    contents = _build(gen_mod, tmp_repo)
    data = json.loads(contents["project_map.json"])
    all_syms = data["symbols"]

    foo = next(
        (s for s in all_syms if s["name"] == "foo" and s["file"] == "utils/a.py"), None
    )
    assert foo is not None
    assert foo["kind"] == "function"
    assert "-> str" in foo["signature"]
    assert "Foo docstring" in (foo["docstring"] or "")

    cls_a = next(
        (s for s in all_syms if s["name"] == "A" and s["file"] == "utils/a.py"), None
    )
    assert cls_a is not None and cls_a["kind"] == "class"

    method = next(
        (s for s in all_syms if s["name"] == "method" and s.get("parent") == "A"),
        None,
    )
    assert method is not None
    assert method["kind"] == "method"


def test_relationships_captured(gen_mod, tmp_repo):
    contents = _build(gen_mod, tmp_repo)
    data = json.loads(contents["project_map.json"])
    pairs = {(r["from"], r["to"]) for r in data["relationships"]}
    assert ("utils.b", "utils.a") in pairs or ("utils.b", "utils.a.foo") in pairs, pairs


# --------------------------------------------------------------------------- #
# Дерево и JSON
# --------------------------------------------------------------------------- #


def test_tree_format(gen_mod, tmp_repo):
    contents = _build(gen_mod, tmp_repo)
    tree = contents["PROJECT_TREE.md"]
    assert tree.startswith("# repo — Project Tree")
    assert "Auto-generated by `scripts/generate_project_map.py`" in tree
    assert "utils/" in tree
    assert "a.py" in tree


def test_json_structure(gen_mod, tmp_repo):
    contents = _build(gen_mod, tmp_repo)
    data = json.loads(contents["project_map.json"])
    assert set(data.keys()) == {
        "project_name",
        "files",
        "symbols",
        "imports",
        "relationships",
    }
    assert data["project_name"] == "repo"
    assert "generated_at" not in data
    for f in data["files"]:
        assert set(f.keys()) == {"path", "is_python", "size_bytes"}


# --------------------------------------------------------------------------- #
# Детерминированность и режим --check
# --------------------------------------------------------------------------- #


def test_determinism(gen_mod, tmp_repo, tmp_path):
    gen_mod.GITIGNORE_PATTERNS = _ignore_patterns(gen_mod, tmp_repo)
    first = gen_mod.build_map_contents(tmp_repo)
    second = gen_mod.build_map_contents(tmp_repo)
    assert first == second, "Повторная генерация дала разный результат"


def test_check_up_to_date(gen_mod, tmp_repo, tmp_path):
    map_dir = tmp_path / "maps"
    map_dir.mkdir()
    gen_mod.GITIGNORE_PATTERNS = _ignore_patterns(gen_mod, tmp_repo)
    contents = gen_mod.build_map_contents(tmp_repo)
    gen_mod.write_files(contents, map_dir)

    before = {p: (map_dir / p).read_text(encoding="utf-8") for p in gen_mod.MAP_FILES}
    problems = gen_mod.check_files(contents, map_dir)
    assert problems == []
    after = {p: (map_dir / p).read_text(encoding="utf-8") for p in gen_mod.MAP_FILES}
    assert before == after


def test_check_detects_divergence_and_does_not_write(gen_mod, tmp_repo, tmp_path):
    map_dir = tmp_path / "maps"
    map_dir.mkdir()
    gen_mod.GITIGNORE_PATTERNS = _ignore_patterns(gen_mod, tmp_repo)
    contents = gen_mod.build_map_contents(tmp_repo)
    gen_mod.write_files(contents, map_dir)

    before = {p: (map_dir / p).read_text(encoding="utf-8") for p in gen_mod.MAP_FILES}

    (tmp_repo / "utils" / "a.py").write_text(
        (tmp_repo / "utils" / "a.py").read_text(encoding="utf-8")
        + "\ndef baz() -> bool:\n    return True\n",
        encoding="utf-8",
    )
    new_contents = gen_mod.build_map_contents(tmp_repo)
    problems = gen_mod.check_files(new_contents, map_dir)
    assert problems, "check должен обнаружить расхождение после изменения модуля"

    after = {p: (map_dir / p).read_text(encoding="utf-8") for p in gen_mod.MAP_FILES}
    assert before == after, "check не должен перезаписывать файлы"


def test_single_module_change_only_affects_its_records(gen_mod, tmp_repo):
    gen_mod.GITIGNORE_PATTERNS = _ignore_patterns(gen_mod, tmp_repo)
    base = _build(gen_mod, tmp_repo)

    (tmp_repo / "utils" / "a.py").write_text(
        (tmp_repo / "utils" / "a.py").read_text(encoding="utf-8")
        + "\ndef only_in_a() -> None:\n    pass\n",
        encoding="utf-8",
    )
    changed = _build(gen_mod, tmp_repo)

    base_data = json.loads(base["project_map.json"])
    changed_data = json.loads(changed["project_map.json"])

    base_by_file = {s["file"]: s for s in base_data["symbols"]}
    changed_by_file = {s["file"]: s for s in changed_data["symbols"]}

    assert base_by_file.get("utils/b.py") == changed_by_file.get("utils/b.py")
    assert base_by_file.get("utils/a.py") != changed_by_file.get("utils/a.py")
