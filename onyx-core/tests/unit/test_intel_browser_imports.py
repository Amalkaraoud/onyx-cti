"""The files the website runs in the browser (Pyodide) must import only the standard library.

onyx-web/scripts/prepare-assets.mjs copies exactly these files into the static site
(with a package marker it writes itself for onyx_core/__init__.py).
A module-level import of a third-party package would break the in-browser engine.
The public edition must also stay independent of the full platform's original
engines in onyx_core.services, so no browser file may import that package.
"""

import ast
import sys
from pathlib import Path

CORE = Path(__file__).resolve().parents[2] / "onyx_core"
BROWSER_FILES = sorted((CORE / "intel").glob("*.py"))


def _module_level_imports(tree: ast.Module) -> list[str]:
    names: list[str] = []
    for node in tree.body:
        if isinstance(node, ast.Import):
            names += [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names.append(node.module)
    return names


def test_browser_engine_files_import_only_stdlib_or_onyx_core():
    offenders = []
    for path in BROWSER_FILES:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for name in _module_level_imports(tree):
            root = name.split(".")[0]
            if root not in sys.stdlib_module_names and root not in {"onyx_core", "__future__"}:
                offenders.append(f"{path.relative_to(CORE.parent)}: {name}")
    assert not offenders, offenders


def test_browser_engine_files_do_not_use_the_original_engines():
    offenders = []
    for path in BROWSER_FILES:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            names: list[str] = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module]
            offenders += [f"{path.name}: {n}" for n in names if n.startswith("onyx_core.services")]
    assert not offenders, offenders
