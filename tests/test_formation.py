"""Exercise the project stream offline and reproduce the separate fictional diagnostic."""

import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from assurance_lab.bootstrap import formation_report, formation_skill, local_dispatch
from assurance_lab.commerce.application import formation as study
from assurance_lab.commerce.domain.ontology import commercial_index
from assurance_lab.contracts import Project
from assurance_lab.evaluation.adapters.archive import read_recording
from assurance_lab.projects.adapters.directory import Directory
from assurance_lab.projects.application import knowledge_view, write_knowledge
from assurance_lab.projects.domain import sources
from tests.test_commerce import manual
from tests.test_commercial_knowledge import OFFER, claim, quote
from tests.test_probes import BASE


class Stream(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.app = local_dispatch(self.root)
        self.project = Project("local", "Commerce")
        self.rev = 1
        self.enterContext(patch("socket.socket", side_effect=AssertionError))
        self.enterContext(
            patch("assurance_lab.harness.adapters.live.post", side_effect=AssertionError)
        )

    def write(self, action, **data):
        result = self.app(BASE + action, dict(data, revision=self.rev))
        self.rev = result["state"]["revision"]
        return result

    def history(self):
        return self.app(BASE + "lab-history", {"revision": self.rev})

    def drafts(self):
        return list(self.history()["knowledge"]["drafts"].values())

    def observe(
        self,
        key,
        *,
        day=1,
        question="Decaf pods",
        origin="shopper",
        permission="public",
        replaces=None,
        market="UK",
        **terms,
    ):
        data = manual()
        captured = f"2026-01-{day:02}"
        data["capture"].update(question=question, captured=captured, market=market)
        data["comparison"].update({"seller": "Dock", "landing_date": captured, **terms})
        data["acquisition"] = {"id": key, "origin": origin, "permission": permission}
        if replaces:
            data["acquisition"]["correction_of"] = replaces
        return self.write("observe", observation=data, parent=None, chat=None)

    def test_event_replay_pattern_and_linked_correction_after_restart(self):
        first = self.observe("first")
        self.assertEqual(self.drafts()[0]["route"], "case")
        self.assertTrue(self.observe("first")["duplicate"])
        self.assertEqual(self.rev, 2)
        self.write("upload", name="copy.txt", text="New footer")
        self.observe("copy")
        self.assertEqual(self.history()["events"][0]["formation"]["route"], "skip")
        self.assertEqual(len(self.drafts()), 1)
        second = self.observe(
            "second", day=3, question="Decaf pods for a small machine?", market="GB"
        )
        left, pattern = self.drafts()
        self.assertEqual(pattern["route"], "pattern")
        self.assertEqual(set(pattern["evidence"]), {first["artefact"], second["artefact"]})
        self.write("review-draft", draft=pattern["id"], choice="kept", note="Check shared origins.")
        revised = self.observe("correction", selected_sku="A", landed="12.50", replaces="first")
        self.app = local_dispatch(self.root)
        old, withdrawn, challenge, survivor = self.drafts()
        self.assertEqual(survivor["route"], "case")
        self.assertEqual(list(survivor["evidence"]), [second["artefact"]])
        self.assertEqual([old["status"], withdrawn["status"]], ["withdrawn"] * 2)
        self.assertEqual(withdrawn["review"]["note"], "Check shared origins.")
        self.assertEqual(challenge["route"], "challenge")
        self.assertEqual(set(challenge["evidence"]), {first["artefact"], revised["artefact"]})
        self.assertEqual(old["id"], left["id"])
        with self.assertRaises(ValueError):
            self.write("review-draft", draft=old["id"], choice="kept", note="Late decision.")
        knowledge = self.history()["knowledge"]
        self.assertFalse(knowledge["beliefs"] or knowledge["patterns"])
        self.assertEqual([s[1] for s in sources(revised["state"])], [revised["state"]["files"][0]])
        self.assertEqual(self.history(), self.history())

    def test_permission_market_origin_and_seller_bound_recurrence(self):
        self.observe("unknown", permission="unknown")
        self.assertIn("Permission", self.history()["events"][0]["formation"]["reason"])
        self.observe("no-sku", expected_sku="")
        self.observe("late", selected_sku="A", landing_date="2026-01-02")
        self.assertFalse(self.drafts())
        self.observe("one", day=3, question="Decaf pods please?")
        self.observe("seller", day=4, seller="Pier")
        self.observe("probe", day=5, origin="research_probe")
        self.observe("us", day=6, market="US")
        self.observe("no-seller", day=7, seller="")
        self.assertEqual([d["route"] for d in self.drafts()], ["case"] * 5)
        self.observe("correction", permission="unknown", replaces="one")
        self.assertEqual(self.drafts()[0]["status"], "withdrawn")
        self.assertEqual(len(self.drafts()), 5)

    def test_repeated_price_alerts_compare_amounts_and_keep_original_text(self):
        for key, quoted, landed, expected in (
            ("first", "12.50", "13", "case"),
            ("padded", "12.50", "13.00", "skip"),
            ("short", "12.5", "13.0", "skip"),
            ("changed", "12.5", "13.10", "case"),
            ("repeat", "12.50", "13.1", "skip"),
        ):
            with self.subTest(key=key):
                self.observe(key, selected_sku="A", quoted=quoted, landed=landed)
                checks = self.history()["events"]
                latest = next(e["formation"] for e in checks if "formation" in e)
                self.assertEqual(latest["route"], expected)
        first, changed = self.drafts()
        self.assertIn("quoted 12.50", first["statement"])
        self.assertIn("GBP 13.10", changed["statement"])

    def test_variant_repeats_distinguish_missing_prices_from_zero(self):
        self.observe("missing", landed="")
        self.observe("zero", landed="0")
        self.observe("repeat", landed="0.00")
        self.observe("no-quote", landed="0", quoted="")
        self.assertEqual(
            [
                e["formation"]["route"]
                for e in reversed(self.history()["events"])
                if "formation" in e
            ],
            ["case", "case", "skip", "case"],
        )

    def test_price_increase_and_explicit_review_cannot_activate_or_reopen(self):
        self.observe("price", selected_sku="A")
        (draft,) = self.drafts()
        self.assertIn("12.50", draft["statement"])
        for edits in (
            {"choice": "publish"},
            {"note": " "},
            {"actor": "other"},
            {"draft": "foreign"},
        ):
            with self.assertRaises(ValueError):
                self.write(
                    "review-draft",
                    **{"draft": draft["id"], "choice": "kept", "note": "Check", **edits},
                )
        result = self.write(
            "review-draft", draft=draft["id"], choice="dismissed", note="Includes shipping."
        )
        self.assertFalse(list(sources(result["state"])))
        self.assertEqual(self.history()["events"][0]["status"], "dismissed")
        self.assertEqual(self.drafts()[0]["status"], "dismissed")
        with self.assertRaises(ValueError):
            self.write("review-draft", draft=draft["id"], choice="kept", note="Try again.")

    def test_replaced_quote_reopens_only_dependent_decision_and_duplicate_is_quiet(self):
        case = self.observe("same", selected_sku="A", landed="12.50")["artefact"]

        def offer(**edits):
            return self.write("save-offer", **{**OFFER, **edits})["state"]["files"][-1]["id"]

        first = offer()
        belief = self.write("save-belief", **claim(case, quote(first)))["entry"]
        offer(seller="Other")
        offer(body=OFFER["body"] + " Footer.")
        self.assertFalse(self.drafts())
        update = offer(body="Includes regular.")
        offer(body="Includes regular.")
        (draft,) = self.drafts()
        self.assertEqual(
            (draft["trigger"], draft["belief"], draft["status"]), (update, belief, "pending")
        )
        offer()
        self.assertEqual(self.drafts()[0]["status"], "withdrawn")
        newest = offer(body="Includes regular.")
        self.assertEqual([d["status"] for d in self.drafts()], ["withdrawn", "pending"])
        self.write("save-belief", **claim(case, quote(newest, wording="regular"), previous=belief))
        self.assertEqual([d["status"] for d in self.drafts()], ["withdrawn"] * 2)

    def test_kept_draft_requires_analyst_evidence_for_the_correct_case(self):
        case = self.observe("one")["artefact"]
        other = self.observe("two", seller="Elsewhere")["artefact"]
        draft = self.drafts()[0]["id"]
        offer = self.write("save-offer", **OFFER)["state"]["files"][-1]["id"]
        payload = claim(case, quote(offer))
        with self.assertRaises(ValueError):
            self.write("save-belief", **payload, draft=draft)
        self.write("review-draft", draft=draft, choice="kept", note="Check selected SKU.")
        with self.assertRaises(ValueError):
            self.write("save-belief", **dict(payload, case=other), draft=draft)
        with self.assertRaises(ValueError):
            self.write("save-belief", **dict(payload, evidence=[]), draft=draft)
        entry = self.write("save-belief", **payload, draft=draft)["entry"]
        self.assertEqual(self.drafts()[0]["decision"], entry)
        self.assertEqual(self.history()["knowledge"]["beliefs"][entry]["draft"], draft)
        with self.assertRaises(ValueError):
            self.write("save-belief", **payload, draft=draft)

    def test_tamper_revocation_cross_project_and_stale_writes(self):
        self.observe("one")
        draft = self.drafts()[0]
        store = Directory(self.root)
        data = {"revision": self.rev, "draft": draft["id"], "choice": "kept", "note": "Verify."}
        with self.assertRaises(PermissionError):
            write_knowledge(
                self.project,
                store,
                Mock(side_effect=["analyst", PermissionError()]),
                commercial_index,
                date.today(),
                "review-draft",
                data,
            )
        with self.assertRaises(PermissionError):
            self.app("/api/chats/review-draft", data)
        with self.assertRaises(ValueError):
            self.app(BASE + "review-draft", dict(data, revision=1))
        state = store.read(self.project)
        with self.assertRaises(ValueError):
            knowledge_view(
                Project("other", "Commerce"),
                dict(state, tenant="other"),
                commercial_index,
                date.today(),
            )
        state["artefacts"][0]["data"]["comparison"]["seller"] = "Changed"
        with self.assertRaises(ValueError):
            knowledge_view(self.project, state, commercial_index, date.today())
        self.assertEqual(self.drafts()[0]["status"], "pending")


class Diagnostic(unittest.TestCase):
    def test_paired_recording_and_removal(self):
        result = formation_report()
        self.assertEqual(result["skill_flips"], ["02"])
        scores = result["scores"]
        self.assertEqual(
            [scores[k]["exact"] for k in ("manual", "offline", "simple", "skill")], [3, 12, 9, 8]
        )
        self.assertEqual(scores["skill"]["false_alerts"], ["02"])
        self.assertEqual(scores["simple"]["errors"], dict.fromkeys(("05", "06", "12"), "pattern"))
        self.assertEqual(result["release"], "hold")
        report = read_recording("formation")["report"]
        report["calls"][0]["result"]["partner"] = "future"
        with self.assertRaises(ValueError):
            study.replay(formation_skill(), report)

    def test_budget_and_input_separation_with_fake_reader(self):
        events = []

        def record(kind, data):
            events.append(kind)

        def complete(prompt, state, schema, tokens):
            self.assertEqual(events[-1], "reserved")
            self.assertEqual(set(state), {"earlier", "event", "replaces"})
            return {"route": "pattern", "partner": "future", "reason": "test", "challenge": "check"}

        model = Mock(complete=complete)
        model.name = study.MODEL
        run = study.run(formation_skill(), model, lambda call: (call(), {}), record)
        self.assertEqual(events, ["started"] + ["reserved", "measured"] * 24 + ["evaluated"])
        self.assertTrue(all(c["result"] is None for c in run["calls"]))
        with self.assertRaises(ValueError):
            study.reservation(24, *next(study.schedule(formation_skill())))
