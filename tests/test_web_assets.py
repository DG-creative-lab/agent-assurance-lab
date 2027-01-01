import json
import tempfile
import unittest
from pathlib import Path

from assurance_lab.commerce.adapters.web_assets import load_assets


class FrontendAssets(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "assets").mkdir()
        (self.root / ".vite").mkdir()
        self.manifest = {
            "index.html": {
                "isEntry": True,
                "file": "assets/entry.js",
                "dynamicImports": ["study"],
                "css": ["assets/app.css"],
            },
            "study": {"file": "assets/study.js", "imports": ["shared"]},
            "shared": {"file": "assets/shared.js"},
            "return.ts": {"isEntry": True, "file": "assets/return.js"},
            "unused": {"file": "assets/extra.js"},
        }
        for chunk in self.manifest.values():
            (self.root / chunk["file"]).write_text("original")
        (self.root / "assets/app.css").write_text("style")
        (self.root / "index.html").write_text('src="/assets/entry.js" href="/assets/app.css"')
        (self.root / "icon.svg").write_text("icon")

    def load(self):
        (self.root / ".vite/manifest.json").write_text(json.dumps(self.manifest))
        return load_assets(self.root)

    def test_public_graph_stays_consistent_during_rebuild(self):
        assets = self.load()
        (self.root / "assets/study.js").write_text("changed")
        self.assertEqual(assets["/assets/study.js"], (b"original", "text/javascript"))
        self.assertEqual(assets["/assets/app.css"], (b"style", "text/css"))
        self.assertEqual(assets["/return.js"], assets["/assets/return.js"])
        self.assertIn("/assets/shared.js", assets)
        self.assertNotIn("/assets/extra.js", assets)
        self.assertNotIn("/.vite/manifest.json", assets)

    def test_reject_incomplete_and_stale_builds(self):
        with self.assertRaises(FileNotFoundError):
            load_assets(self.root)
        for path in ("assets/../return.js", "assets/data.json", "assets/a.js.map"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                self.manifest["study"]["file"] = path
                self.load()
        self.manifest["study"]["file"] = "assets/study.js"
        self.manifest["index.html"]["file"] = "assets/extra.js"
        with self.assertRaisesRegex(ValueError, "Stale"):
            self.load()
        self.manifest["index.html"]["file"] = "assets/entry.js"
        self.manifest["study"]["file"] = "assets/missing.js"
        with self.assertRaises(FileNotFoundError):
            self.load()
