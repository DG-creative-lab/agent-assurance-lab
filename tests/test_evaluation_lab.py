"""Exercise the public dispatch boundary with disposable operator and visitor workspaces."""

import json
import unittest
from contextlib import redirect_stderr
from datetime import UTC, datetime, timedelta
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from assurance_lab.__main__ import main
from assurance_lab.bootstrap import local_dispatch, replay_passage_study
from assurance_lab.evaluation.adapters.archive import read_recording
from assurance_lab.workspace.domain import VerifiedIdentity
from tests.test_evidence_quality import BODY, CHECK, CLAIM, LINK, SOURCE
from tests.test_probes import BASE, overview


class EvaluationLabTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.app = local_dispatch(self.root)
        self.revision = 1

    def write(self, action, **fields):
        result = self.app(BASE + action, dict(fields, revision=self.revision))
        self.revision = result["state"]["revision"]
        return result

    def observe(self, **meta):
        document = overview()
        document["ai_overview"] = {
            "text_blocks": [{"snippet": CLAIM}],
            "references": [{"link": LINK}],
        }
        return self.write(
            "observe",
            chat=None,
            parent=None,
            observation={
                "kind": "serpapi",
                "data": document,
                "capture": {"market": "GB"},
                "comparison": {"target": "Harbour"},
                "acquisition": meta,
            },
        )

    def upload(self, text=SOURCE):
        return self.write("upload", name="Page.txt", text=text)["state"]["source_checks"][-1]

    def history(self):
        return self.app(BASE + "lab-history", {"revision": self.revision})

    def test_catalogue_and_recordings_are_passive_and_allowlisted(self):
        with (
            patch("assurance_lab.bootstrap.memory_experiment") as run,
            patch(
                "assurance_lab.commerce.application.consideration.consideration_study"
            ) as simulate,
        ):
            cat = self.app(BASE + "catalogue", {})
            self.assertIn("evaluations", cat["platform"])
            self.assertEqual(len(cat["studies"]), 25)
            self.assertIn("cost", {s["id"] for s in cat["studies"]})
            self.assertIn("adaptive", {s["id"] for s in cat["studies"]})
            self.assertIn("failures", {s["id"] for s in cat["studies"]})
            self.assertIn("falsification", {s["id"] for s in cat["studies"]})
            self.assertIn("generalisation", {s["id"] for s in cat["studies"]})
            self.assertIn("formation", {s["id"] for s in cat["studies"]})
            for study in cat["studies"]:
                if study["id"] not in {"cycle", "paired", "single"}:
                    self.assertTrue(self.app(BASE + "lab-recording", {"study": study["id"]}))
            for arg in [{"study": "../../.env.local"}, {"study": "memory", "path": "other"}]:
                with self.assertRaises(ValueError):
                    self.app(BASE + "lab-recording", arg)
            run.assert_not_called()
            simulate.assert_not_called()
        self.assertEqual(self.history()["events"], [])
        self.assertNotIn("instructions", self.app(BASE + "lab-release", {}))

    def test_no_ambient_platform_grant_for_project_actor_or_demo(self):
        actor = VerifiedIdentity("local", "preview", datetime.now(UTC) + timedelta(hours=1))
        for app in (
            local_dispatch(self.root, identity=lambda: actor),
            local_dispatch(self.root, demo=True, platform_access=lambda _: True),
        ):
            for prefix in (BASE, "/api/chats/"):
                cat = app(prefix + "catalogue", {})
                self.assertFalse(cat["studies"] or cat["platform"])
                self.assertEqual(bool(cat["project"]), prefix == BASE)
                with self.assertRaises(ValueError):
                    app(prefix + "catalogue", {"admin": True})
                for action in (
                    "lab",
                    "study",
                    "routes",
                    "replay",
                    "lab-release",
                    "memory",
                    "lab-recording",
                ):
                    with self.assertRaises(PermissionError):
                        app(
                            prefix + action,
                            {"mode": "rules"} if action == "memory" else {"study": "skills"},
                        )
            with self.assertRaises(PermissionError):
                app("/api/chats/lab-history", {"revision": 1})

    def test_revocation_before_delivery_and_missing_project(self):
        grant = Mock(side_effect=[True, False])
        app = local_dispatch(self.root, platform_access=grant)
        with self.assertRaises(PermissionError):
            app(BASE + "lab-recording", {"study": "skills"})
        with self.assertRaises(PermissionError):
            app("/api/p/not-a-project/catalogue", {})
        with self.assertRaises(PermissionError):
            local_dispatch(self.root, identity=lambda: None, platform_access=lambda _: True)(
                BASE + "catalogue", {}
            )

    def test_skill_view_delivers_the_replayed_snapshot_without_side_effects(self):
        def snapshot():
            return {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

        before = snapshot()
        summary = replay_passage_study()
        with (
            patch("assurance_lab.harness.adapters.live.post") as post,
            patch("assurance_lab.bootstrap.passage_release") as release,
            patch(
                "assurance_lab.evaluation.adapters.archive.read_recording", wraps=read_recording
            ) as read,
        ):
            result = self.app(BASE + "lab-recording", {"study": "skills"})
            read.assert_called_once_with("skills")
            post.assert_not_called()
            release.assert_not_called()
        self.assertEqual(snapshot(), before)
        self.assertEqual(result["studyId"], summary["study_id"])
        study = json.loads(result["studyJson"])
        self.assertEqual(study, read_recording("skills")["study"])
        report = study["report"]
        self.assertEqual(report["gate"], summary["gate"])
        self.assertEqual(report["gate"]["status"], "hold")
        self.assertEqual(report["winner"], summary["candidate"])

    def test_skill_view_and_cli_reject_altered_or_incomplete_recordings(self):
        original = read_recording("skills")["study"]["cases"]["holdout"][0]["input"]
        for field, value in (
            (("report", "gate", "status"), "eligible for review"),
            (("report", "gate", "status"), "unknown"),
            (("report", "gate", "candidate", "correct"), 0),
            (("report", "development", "manual", "correct"), 0),
            (("cases", "holdout", 0, "input", "passage"), "Replacement"),
            (("cases", "holdout", 0, "input"), dict(reversed(original.items()))),
            (("report", "rows", 0, "quote"), "Invented"),
            # Training telemetry changes the identity without changing the gate.
            (("report", "rows", 0, "ms"), 1),
            (("report", "gate"), None),
            (("report", "rows"), []),
            (("report", "study_id"), "another run"),
            (("study_id",), "another run"),
        ):
            data = read_recording("skills")
            target = data["study"]
            for key in field[:-1]:
                target = target[key]
            target[field[-1]] = value
            with (
                self.subTest(field=field, value=value),
                patch(
                    "assurance_lab.evaluation.adapters.archive.read_recording", return_value=data
                ),
            ):
                with self.assertRaisesRegex(ValueError, "unavailable"):
                    self.app("/api/chats/lab-recording", {"study": "skills"})
                with (
                    patch("sys.argv", ["assurance_lab", "--skill-replay"]),
                    redirect_stderr(StringIO()) as errors,
                    self.assertRaises(SystemExit) as rejected,
                ):
                    main()
                self.assertEqual(rejected.exception.code, 2)
                self.assertIn("unavailable", errors.getvalue())

    def test_skill_recording_cannot_be_retargeted(self):
        with patch("assurance_lab.evaluation.adapters.archive.read_recording") as read:
            for request in ({"study": "skill-run"}, {"study": "skills", "study_id": "other"}):
                with self.assertRaises(ValueError):
                    self.app(BASE + "lab-recording", request)
            read.assert_not_called()
        with patch(
            "assurance_lab.evaluation.adapters.archive.published_study_id", return_value="other"
        ):
            with self.assertRaisesRegex(ValueError, "unavailable"):
                self.app(BASE + "lab-recording", {"study": "skills"})
            with self.assertRaisesRegex(ValueError, "unavailable"):
                replay_passage_study()

    def test_trigger_is_offline_preserves_judgment_and_acknowledges_once(self):
        post = self.enterContext(patch("assurance_lab.harness.adapters.live.post"))
        self.enterContext(patch("urllib.request.urlopen", side_effect=AssertionError))
        case = self.observe()["artefact"]
        first = self.upload(SOURCE.replace("GB", "UK"))
        self.assertEqual(first["outcome"], "first")
        saved = self.write("cite-probe", id=case, review=CHECK | {"file": first["file"]})
        changed = self.upload(SOURCE.replace(BODY, CLAIM))
        self.assertEqual(changed["outcome"], "changed")
        self.assertEqual(changed["previous"], first["file"])
        self.assertEqual(self.upload(SOURCE.replace(BODY, CLAIM + "  "))["outcome"], "duplicate")
        self.app = local_dispatch(self.root)
        history = self.history()
        task = {"case": case, "event": changed["id"]}
        self.assertEqual(history["pending"], [task])
        self.assertEqual(history["events"][0]["usage"]["requests"], 0)
        self.assertNotIn(BODY, json.dumps(history))
        with self.assertRaises(ValueError):
            self.write("acknowledge-source", event=first["id"], case=case)
        state = self.write("acknowledge-source", **task)["state"]
        self.assertEqual(state["citation_reviews"], saved["state"]["citation_reviews"])
        self.assertEqual(state["artefacts"], saved["state"]["artefacts"])
        self.app = local_dispatch(self.root)
        self.assertFalse(self.history()["pending"])
        self.assertEqual(self.history()["events"][0]["status"], "acknowledged")
        with self.assertRaises(ValueError):
            self.write("acknowledge-source", **task)
        post.assert_not_called()

    def test_market_variant_freshness_and_corrections(self):
        obs = self.observe()
        for text, reason in [
            (SOURCE.replace("GB", "US"), "unmatched"),
            (SOURCE.replace("variant=2", "variant=3"), "unmatched"),
            (SOURCE.replace("2099", "2020"), "ineligible"),
            (SOURCE.replace("2026", "2098"), "ineligible"),
            ("ordinary notes", "ineligible"),
        ]:
            self.assertEqual(self.upload(text)["outcome"], reason)
        self.assertFalse(self.history()["pending"])
        first = self.upload()
        self.assertEqual(self.upload(SOURCE.replace("2026", "2025"))["outcome"], "older")
        self.assertEqual(self.history()["pending"][0]["event"], first["id"])
        new = self.observe(id="corrected", correction_of=obs["attempt"])
        self.assertEqual(self.history()["current"], [new["artefact"]])
        self.assertFalse(self.history()["pending"])
        self.assertEqual(
            self.upload(SOURCE.replace(BODY, "New page text"))["cases"], [new["artefact"]]
        )

    def test_stale_revisions_and_cross_project_events_are_rejected(self):
        self.observe()
        self.upload()
        task = self.history()["pending"][0]
        project = self.app("/api/new-project", {"name": "other", "instructions": ""})
        other = "/api/p/" + project["id"] + "/"
        self.assertEqual(self.app(other + "lab-history", {"revision": 1})["events"], [])
        for prefix in (BASE, other):
            with self.assertRaises(ValueError):
                self.app(prefix + "acknowledge-source", task | {"revision": 1})
        self.assertEqual(self.history()["pending"], [task])
        with self.assertRaises(ValueError):
            self.app(BASE + "lab-history", {"revision": 1})

    def test_expiry_rechecked_when_opening_and_acknowledging(self):
        self.observe()
        self.upload(SOURCE.replace("2099-01-01", datetime.now(UTC).date().isoformat()))
        task = self.history()["pending"][0]
        with patch("assurance_lab.bootstrap.datetime") as clock:
            clock.now.return_value = datetime.now(UTC) + timedelta(days=1)
            self.assertFalse(self.history()["pending"])
            with self.assertRaises(ValueError):
                self.write("acknowledge-source", **task)
            self.assertEqual(self.history()["events"][0]["status"], "first")

    def test_approval_result_and_observation_have_separate_triggers(self):
        case = self.observe()["artefact"]
        self.upload()
        plan = self.app(
            BASE + "plan-evidence",
            {
                "revision": self.revision,
                "artefact": case,
                "engine": "literal",
                "selection": {"claim": CLAIM, "product": "Harbour mixed pack"},
            },
        )
        self.write("approve-evidence", id=plan["id"], approve=True)
        events = self.history()["events"]
        self.assertEqual(
            [e["trigger"] for e in events],
            ["Recorded result", "User approval", "Source upload", "User submission"],
        )
        self.assertEqual(events[0]["id"], events[1]["id"])
        self.assertEqual(events[0]["usage"]["requests"], 0)
        self.assertEqual(events[0]["case"], case)
