"""Changes that must never silently drop a system check."""

import unittest
from unittest.mock import patch

from plan import changed_paths, select


class SelectionTests(unittest.TestCase):
    def test_impact(self):
        for paths, expected in [
            (["README.md", "docs/workspace.md"], []),
            (["web/src/Reader.tsx"], ["web"]),
            (["web/tests/reader.test.ts"], ["web"]),
            (["web/tsconfig.json"], ["web"]),
            (["web/eslint.config.mjs"], ["web"]),
            (["web/vite.config.ts"], ["web"]),
            (["assurance_lab/commerce/adapters/http.py"], ["python", "web"]),
            (["web/e2e/host.py"], ["python", "web"]),
            (["web/src/Reader.tsx"], ["web"]),
            (["web/scripts/check-source.ts"], ["web"]),
            (["web/package-lock.json"], ["web"]),
            (["docs/uk-shopping-quality.csv"], ["python"]),
            (["web/challenge-review.html"], ["python", "web"]),
            (["web/src/merchant-cases.json"], ["python", "web"]),
            (["assurance_lab/commerce/skills/assess-passage/SKILL.md"], ["python"]),
            (["assurance_lab/projects/application.py"], ["python"]),
            (["migrations/004_experiments.sql"], ["postgres"]),
            (["tests/test_evidence.py"], ["postgres", "python"]),
            (["tests/test_evidence_quality.py"], ["python"]),
            (["tests/postgres_cluster.py"], ["postgres", "python"]),
            (["assurance_lab/plugins/ai_visibility/domain.py"], ["postgres", "python"]),
            (["assurance_lab/contracts.py"], ["postgres", "python"]),
            (["assurance_lab/workspace/domain.py"], ["postgres", "python"]),
            (["web/public/icon.svg", "migrations/002_catalogue.sql"], ["postgres", "web"]),
        ]:
            with self.subTest(paths=paths):
                self.assertEqual(select(paths), expected)

    def test_unknown_and_shared_changes_expand_coverage(self):
        for paths in (
            [],
            ["new-module/domain.py"],
            ["pyproject.toml"],
            ["Makefile"],
            ["ci/plan.py"],
            [".github/workflows/ci.yml"],
            ["assurance_lab/bootstrap.py"],
        ):
            with self.subTest(paths=paths):
                self.assertEqual(select(paths), ["postgres", "python", "web"])

    @patch("plan.subprocess.check_output")
    def test_moved_source_deletions_and_unusual_names_survive_the_diff(self, git):
        git.side_effect = ["abc\n", b"docs/new.md\0web/src/old.jsx\0migrations/a\nb.sql\0"]
        self.assertEqual(select(changed_paths("abc")), ["postgres", "web"])
        self.assertIn("--no-renames", git.call_args.args[0])
        self.assertIn("-z", git.call_args.args[0])

    def test_merge_group_or_unexpected_base_runs_everything(self):
        with patch("plan.subprocess.check_output", return_value="different\n"):
            for base in ("", "abc"):
                self.assertEqual(select(changed_paths(base)), ["postgres", "python", "web"])
