"""Checks that every code, config and script file starts with a header that
describes it and shows how to use it, and that every function and class in
the package and the scripts has a docstring (a course requirement).

Python files (package, scripts, tests, tasks, examples) need a module
docstring whose first line describes the file and which has a Usage section.
Configs and shell, Slurm and container files need a leading comment block.
Prompt templates are exempt: their text is sent to the models, and is part of
the stored results' keys.

Usage:
    uv run pytest tests/test_headers.py
"""

import ast
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def python_files(*folders: str) -> list[Path]:
    """All .py files under the given folders of harness/, outside __pycache__."""
    return sorted(
        p
        for folder in folders
        for p in (ROOT / folder).rglob("*.py")
        if "__pycache__" not in p.parts
    )


FILES = python_files("src", "tests", "tasks", "scripts", "examples")
DOCUMENTED = python_files("src", "scripts")
# Local scratch configs (tmp_*.yaml) are excluded from git and never committed.
CONFIGS = sorted(p for p in (ROOT / "configs").glob("*.yaml") if not p.name.startswith("tmp_"))
SHELL = sorted(
    [*(ROOT / "scripts").glob("*.sbatch"), *(ROOT / "docker").rglob("*")],
    key=str,
)
SHELL = [p for p in SHELL if p.is_file()]


def rel(path: Path) -> str:
    """Test id: the path relative to harness/."""
    return str(path.relative_to(ROOT))


def test_files_were_found():
    assert len(FILES) > 30
    assert len(DOCUMENTED) > 60
    assert len(CONFIGS) > 20
    assert SHELL


@pytest.mark.parametrize("path", FILES, ids=rel)
def test_file_has_a_header_with_usage(path):
    docstring = ast.get_docstring(ast.parse(path.read_text(encoding="utf-8")))
    assert docstring, "missing module docstring"
    assert len(docstring.splitlines()[0]) > 10, "first line should describe the file"
    assert "Usage" in docstring, "header has no Usage section"


@pytest.mark.parametrize("path", DOCUMENTED, ids=rel)
def test_every_function_and_class_has_a_docstring(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    kinds = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
    missing = [
        f"{node.name} (line {node.lineno})"
        for node in ast.walk(tree)
        if isinstance(node, kinds) and not ast.get_docstring(node)
    ]
    assert not missing, f"no docstring: {', '.join(missing)}"


@pytest.mark.parametrize("path", CONFIGS, ids=rel)
def test_config_starts_with_a_comment(path):
    first = path.read_text(encoding="utf-8").lstrip().splitlines()[0]
    assert first.startswith("#"), "config has no header comment"


@pytest.mark.parametrize("path", SHELL, ids=rel)
def test_shell_and_container_files_start_with_a_comment(path):
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if lines[0].startswith("#!"):
        lines = lines[1:]
    assert lines[0].startswith("#"), "no header comment"
