"""Check static Python imports, including relative imports. This is not a code sandbox."""

import ast
import sys
import unittest
from importlib.util import resolve_name
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "assurance_lab"
# Allowed dependencies within each module. Cross-module collaboration uses contracts and ports.
LAYERS = {
    "domain": {"domain"},
    "ports": {"ports", "domain"},
    "application": {"application", "domain", "ports"},
    "adapters": {"application", "domain", "ports", "adapters"},
    "manifest": {"manifest"},
    "__init__": set(),
}


def imports(source, package):
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            for name in node.names:
                yield name.name
        elif isinstance(node, ast.ImportFrom):
            base = resolve_name("." * node.level + (node.module or ""), package)
            for name in node.names:
                yield f"{base}.{name.name}"


def allowed(owner, target):
    if target[0] != "assurance_lab":
        return target[0] in sys.stdlib_module_names or "adapters" in owner
    path = target[1:]
    if owner[0] == "bootstrap":
        return True
    if owner[0] == "__main__":
        return path[:1] == ("bootstrap",) or path[:2] == ("workspace", "domain")
    if path[:1] == ("contracts",):
        return True
    if len(owner) < 2 or owner == ("plugins", "__init__"):
        return False
    # Each plugin is its own module, even when two plugins address the same commerce domain.
    index = 2 if owner[0] == "plugins" else 1
    return (
        len(path) > index
        and owner[:index] == path[:index]
        and path[index] in LAYERS.get(owner[index], set())
    )


class BoundaryTests(unittest.TestCase):
    def test_package_imports(self):
        for file in ROOT.rglob("*.py"):
            owner = file.relative_to(ROOT).with_suffix("").parts
            package = ".".join(("assurance_lab", *owner[:-1]))
            for dependency in imports(file.read_text(encoding="utf-8"), package):
                with self.subTest(file=str(file.relative_to(ROOT)), dependency=dependency):
                    self.assertTrue(allowed(owner, tuple(dependency.split("."))))

    def test_examples_of_rejected_dependencies(self):
        for owner, source in (
            ("workspace.domain", "from .adapters import memory"),
            ("workspace.application", "from ..plugins.ai_visibility import manifest"),
            ("plugins.recommendation_fit.domain", "from ..ai_visibility import manifest"),
            ("experiments.domain", "import fastapi"),
            ("experiments.domain", "from ..commerce import offers"),
            ("experiments.application", "from ..evidence import domain"),
            ("experiments.adapters.offline", "from ..workspace import ports"),
            ("contracts", "from assurance_lab import bootstrap"),
            ("__main__", "from assurance_lab.plugins.ai_visibility import manifest"),
            ("evidence.application", "from ..workspace import application"),
            ("evidence.adapters.memory", "from assurance_lab.workspace.adapters import postgres"),
            ("evidence.ports", "from . import application"),
        ):
            with self.subTest(owner=owner, source=source):
                package = "assurance_lab." + owner.rpartition(".")[0]
                (dependency,) = imports(source, package.rstrip("."))
                self.assertFalse(allowed(tuple(owner.split(".")), tuple(dependency.split("."))))
