"""The files the website runs in the browser (Pyodide) must import only the standard library.

web/scripts/prepare-assets.mjs copies every module of onyx_engine into the static
site. A module-level import of a third-party package would break the in-browser engine.
"""

import ast
import sys
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[1] / "onyx_engine"
BROWSER_FILES = sorted(ENGINE.glob("*.py"))


def _imports(tree: ast.Module) -> list[str]:
    names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names += [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names.append(node.module)
    return names


def test_engine_modules_exist():
    assert {p.name for p in BROWSER_FILES} >= {"__init__.py", "bridge.py", "model.py", "scoring.py"}


def test_browser_engine_files_import_only_stdlib_or_onyx_engine():
    offenders = []
    for path in BROWSER_FILES:
        for name in _imports(ast.parse(path.read_text(encoding="utf-8"))):
            root = name.split(".")[0]
            if root not in sys.stdlib_module_names and root not in {"onyx_engine", "__future__"}:
                offenders.append(f"{path.name}: {name}")
    assert not offenders, offenders
