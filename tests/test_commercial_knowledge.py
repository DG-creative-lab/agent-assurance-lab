"""Exercise the project API end to end with disposable files and no provider access."""

import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from assurance_lab.bootstrap import local_dispatch
from assurance_lab.commerce.domain.ontology import commercial_index
from assurance_lab.contracts import Project
from assurance_lab.projects.adapters.directory import Directory
from assurance_lab.projects.application import knowledge_view, write_knowledge
from tests.test_commerce import manual
from tests.test_probes import BASE

OFFER = {
    "market": "GB",
    "brand": "Harbour",
    "product": "Mixed pack",
    "seller": "Dock",
    "source": "https://shop.example/pods?size=10",
    "variant": "A",
    "body": "This pack contains only decaf.",
    "captured": "2026-01-01",
    "review_by": "2099-01-01",
}


def quote(file, role="support", wording="only decaf"):
    return {"file": file, "role": role, "quote": wording}


def claim(case, *refs, previous=None):
    return {
        "case": case,
        "statement": "The pack appears suitable.",
        "decision": "Check the selected SKU.",
        "challenge": "A regular capsule would rule it out.",
        "previous": previous,
        "evidence": list(refs),
    }


class ProjectKnowledgeTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.project = Project("local", "Commerce")
        self.app = local_dispatch(self.root)
        self.revision = 1
        self.enterContext(
            patch("assurance_lab.harness.adapters.live.post", side_effect=AssertionError)
        )
        self.enterContext(patch("socket.socket", side_effect=AssertionError))

    def write(self, action, **fields):
        result = self.app(BASE + action, dict(fields, revision=self.revision))
        self.revision = result["state"]["revision"]
        return result

    def observe(self, key="one", target="Harbour", correction=None):
        data = manual()
        data["comparison"]["target"] = target
        data["acquisition"] = {"id": key, "origin": "research_probe", "permission": "public"}
        if correction:
            data["acquisition"]["correction_of"] = correction
        return self.write("observe", observation=data, chat=None, parent=None)["artefact"]

    def offer(self, **edits):
        return self.write("save-offer", **{**OFFER, **edits})["state"]["files"][-1]["id"]

    def belief(self, case, *refs, previous=None):
        return self.write("save-belief", **claim(case, *refs, previous=previous))["entry"]

    def pattern(self, *ids, previous=None):
        return self.write(
            "propose-pattern",
            beliefs=list(ids),
            statement="A suitable pack recurs.",
            challenge="The same listing may have been copied.",
            previous=previous,
        )["entry"]

    def view(self):
        return self.app(BASE + "lab-history", {"revision": self.revision})["knowledge"]

    def test_market_alias_different_sellers_and_variant_never_imply_consideration(self):
        case = self.observe(target="Unmentioned")
        first = self.offer()
        second = self.offer(seller="Pier", market="UK")
        oversea = self.offer(market="US")
        different = self.offer(variant="B", source="https://shop.example/pods?size=20")
        view = self.view()
        mission = view["missions"][case]
        self.assertIs(mission["mention"], False)
        self.assertEqual(mission["consideration"], "unknown")
        self.assertEqual(mission["origin"], "research_probe")
        self.assertEqual(mission["market"], "GB")
        a, b, c, d = [view["offers"][i] for i in (first, second, oversea, different)]
        self.assertEqual(len({r["offer"] for r in (a, b, c, d)}), 4)
        self.assertEqual(a["product_id"], d["product_id"])
        self.assertEqual(a["variant_id"], b["variant_id"])
        self.assertNotEqual(a["variant_id"], d["variant_id"])
        self.assertNotEqual(a["seller_id"], b["seller_id"])
        for wrong in (oversea, different):
            with self.assertRaises(ValueError):
                self.belief(case, quote(first), quote(wrong))
        saved = self.belief(case, quote(first), quote(second))
        facts = self.view()["beliefs"][saved]["facts"]
        self.assertEqual({r["seller"] for r in facts}, {"Dock", "Pier"})
        self.assertTrue(all(f["same_day"] for f in facts))

    def test_correction_reopens_only_dependent_beliefs_and_pattern_across_restart(self):
        case, other = self.observe(), self.observe("two")
        a, b = self.offer(), self.offer(seller="Pier")
        left = self.belief(case, quote(a))
        right = self.belief(other, quote(b))
        proposal = self.pattern(left, right)
        before = self.view()
        self.assertEqual(before["patterns"][proposal]["status"], "proposed")
        self.offer()
        self.assertEqual(self.view()["beliefs"][left]["status"], "recorded")
        newer = self.offer(body="This pack includes regular coffee.", variant="B")
        self.app = local_dispatch(self.root)
        view = self.view()
        self.assertEqual(view["beliefs"][right], before["beliefs"][right])
        revised = view["beliefs"][left]
        self.assertEqual(revised["status"], "needs_review")
        self.assertEqual(revised["issues"][0]["replacement"], newer)
        self.assertEqual(
            view["patterns"][proposal]["issues"], [{"belief": left, "reason": "needs_review"}]
        )
        for field in ("stamp", "initial", "facts", "decision", "mission", "challenge", "statement"):
            self.assertEqual(revised[field], before["beliefs"][left][field])
        self.assertEqual(view["offers"][a]["body"], OFFER["body"])
        with self.assertRaises(ValueError):
            self.belief(case, quote(a))
        with self.assertRaises(ValueError):
            self.pattern(left, right)
        replacement = self.belief(case, quote(b), previous=left)
        updated = self.pattern(replacement, right, previous=proposal)
        self.assertEqual(self.view()["beliefs"][left]["successor"], replacement)
        self.assertEqual(self.view()["patterns"][proposal]["successor"], updated)
        self.assertEqual(self.view()["patterns"][proposal]["status"], "superseded")
        with self.assertRaises(ValueError):
            self.belief(case, quote(b), previous=left)
        events = self.app(BASE + "lab-history", {"revision": self.revision})["events"]
        self.assertEqual(events[0]["trigger"], "Analyst revision")

    def _check_replacement_newlines(self, action):
        case = self.observe()
        first = self.offer()
        belief = self.belief(case, quote(first))
        body = "Includes regular.\r\nNew description.\rSee label."
        if action == "save-offer":
            incoming = self.offer(body=body)
        else:
            original = Directory(self.root).read(self.project)["files"][-1]
            headers, _ = original["text"].split("\n\n", 1)
            raw = headers.replace("\n", "\r\n") + "\r\n\r\n" + body
            result = self.write("upload", name="updated.txt", text=raw)
            incoming = result["state"]["files"][-1]["id"]

        self.app = local_dispatch(self.root)
        view = self.view()
        expected = "Includes regular.\nNew description.\nSee label."
        self.assertEqual(view["offers"][incoming]["body"], expected)
        (draft,) = [d for d in view["drafts"].values() if d.get("belief") == belief]
        self.assertEqual((draft["trigger"], draft["status"]), (incoming, "pending"))
        revised = self.belief(case, quote(incoming, wording=expected), previous=belief)
        self.assertEqual(self.view()["beliefs"][belief]["successor"], revised)

    def test_save_offer_newlines_survive_restart_and_revision(self):
        self._check_replacement_newlines("save-offer")

    def test_structured_upload_newlines_survive_restart_and_revision(self):
        self._check_replacement_newlines("upload")

    def test_edited_replacement_still_invalidates_draft(self):
        case = self.observe()
        self.belief(case, quote(self.offer()))
        incoming = self.offer(body="Includes regular.\r\nNew description.")
        self.view()
        path = Directory(self.root).folder(self.project) / "files" / f"{incoming}.txt"
        path.write_text(path.read_text().replace("regular", "decaf"))
        with self.assertRaisesRegex(ValueError, "Project content changed"):
            self.view()

    def test_expiry_narrows_then_expires_without_writing_or_resurrecting_old_terms(self):
        case = self.observe()
        today = datetime.now(UTC)
        first = self.offer(review_by=today.date().isoformat())
        second = self.offer(seller="Pier", review_by=(today + timedelta(days=1)).date().isoformat())
        belief = self.belief(case, quote(first), quote(second))
        old = self.offer(seller="Market")
        self.offer(
            seller="Market", captured=today.date().isoformat(), review_by=today.date().isoformat()
        )
        with patch("assurance_lab.bootstrap.datetime") as clock:
            clock.now.return_value = today + timedelta(days=1)
            view = self.view()
            self.assertEqual(view["beliefs"][belief]["status"], "narrowed")
            self.assertEqual(
                view["beliefs"][belief]["remaining"], [view["offers"][second]["offer"]]
            )
            self.assertEqual(view["offers"][old]["status"], "replaced")
            clock.now.return_value = today + timedelta(days=2)
            self.assertEqual(self.view()["beliefs"][belief]["status"], "expired")
        self.assertEqual(self.app(BASE + "open", {})["state"]["revision"], self.revision)

    def test_counterevidence_and_corrected_answer_are_preserved(self):
        case = self.observe()
        first = self.offer()
        other = self.offer(seller="Other", body="Two regular capsules.")
        saved = self.belief(case, quote(first), quote(other, "counter", "Two regular capsules."))
        item = self.view()["beliefs"][saved]
        self.assertEqual(item["status"], "disputed")
        self.assertEqual(item["facts"][1]["role"], "counter")
        with self.assertRaises(ValueError):
            self.pattern(saved, saved)
        replacement = self.observe("second", correction="one")
        view = self.view()
        self.assertIn(replacement, view["missions"])
        self.assertNotIn(case, view["missions"])
        self.assertEqual(view["beliefs"][saved]["issues"], [{"reason": "answer_changed"}])
        with self.assertRaises(ValueError):
            self.belief(case, quote(first))

    def test_project_and_tenant_scope_stale_writes_and_revocation(self):
        case = self.observe()
        first = self.offer()
        data = claim(case, quote(first))
        other = self.app("/api/new-project", {"name": "Client B", "instructions": ""})
        for base, err in (
            ("/api/p/" + other["id"] + "/", ValueError),
            ("/api/chats/", PermissionError),
        ):
            with self.assertRaises(err):
                self.app(base + "save-belief", dict(data, revision=1))
        with self.assertRaises(PermissionError):
            self.app("/api/chats/save-offer", dict(OFFER, revision=1))
        with self.assertRaises(ValueError):
            self.app(BASE + "save-belief", dict(data, revision=1))
        with self.assertRaises(ValueError):
            self.write("save-belief", **data, tenant="other")
        store = Directory(self.root)
        state = store.read(self.project)
        other = Project("another", "Commerce")
        with self.assertRaises(PermissionError):
            knowledge_view(other, state, commercial_index, datetime.now(UTC).date())
        alt = commercial_index(other, state["artefacts"], state["files"], datetime.now(UTC).date())
        self.assertNotEqual(
            self.view()["offers"][first]["variant_id"], alt["offers"][first]["variant_id"]
        )
        with self.assertRaises(PermissionError):
            write_knowledge(
                self.project,
                store,
                Mock(side_effect=["analyst", PermissionError()]),
                commercial_index,
                datetime.now(UTC).date(),
                "save-belief",
                dict(data, revision=self.revision),
            )
        self.assertFalse(self.view()["beliefs"])

    def test_no_unbound_quotes_duplicate_dependencies_or_malformed_header(self):
        case = self.observe()
        for edit in (
            {"seller": "A\nMarket: US"},
            {"source": "http://example.org"},
            {"market": ""},
            {"captured": "2099-01-01"},
            {"review_by": "2020-01-01"},
            {"body": " "},
        ):
            with self.assertRaises(ValueError):
                self.offer(**edit)
        source = self.offer()
        for refs in (
            [quote(source, wording="invented")],
            [quote(source), quote(source)],
            [quote(source, "counter")],
            [quote("unknown")],
        ):
            with self.assertRaises(ValueError):
                self.belief(case, *refs)
        one = self.belief(case, quote(source))
        two = self.belief(case, quote(source))
        with self.assertRaises(ValueError):
            self.pattern(one, two)

    def test_citation_attribution_and_repeated_pages_do_not_imply_independence(self):
        data = manual()
        data["capture"]["link"] = OFFER["source"] + "&utm_source=probe"
        case = self.write("observe", chat=None, parent=None, observation=data)["artefact"]
        other = self.observe("second")
        source = self.offer()
        left = self.belief(case, quote(source))
        right = self.belief(other, quote(source))
        proposal = self.pattern(left, right)
        view = self.view()
        self.assertTrue(view["beliefs"][left]["facts"][0]["cited"])
        self.assertFalse(view["beliefs"][right]["facts"][0]["cited"])
        self.assertEqual(view["patterns"][proposal]["shared"], 1)
        self.assertEqual(view["patterns"][proposal]["pages"], 1)
        self.assertEqual(view["patterns"][proposal]["status"], "proposed")

    def test_late_import_does_not_overwrite_newer_page_or_revive_an_earlier_decision(self):
        case = self.observe()
        first = self.offer(captured="2026-02-01")
        original = self.belief(case, quote(first))
        self.offer(captured="2026-01-01", body="An older copy.")
        self.assertEqual(self.view()["beliefs"][original]["status"], "recorded")
        self.offer(captured="2026-02-01", body="Different conditions.")
        self.offer(captured="2026-02-01")
        view = self.view()
        self.assertEqual(view["beliefs"][original]["status"], "needs_review")
        self.assertFalse(view["beliefs"][original]["facts"][0]["same_day"])

    def test_copied_knowledge_is_rejected_even_with_identical_local_ids(self):
        case = self.observe()
        saved = self.belief(case, quote(self.offer()))
        state = Directory(self.root).read(self.project)
        self.assertIn(
            saved,
            knowledge_view(self.project, state, commercial_index, datetime.now(UTC).date())[
                "beliefs"
            ],
        )
        for other in (Project("other", "Commerce"), Project("local", "Other")):
            copied = {**state, "id": other.project_id, "tenant": other.tenant_id}
            with self.assertRaises(ValueError):
                knowledge_view(other, copied, commercial_index, datetime.now(UTC).date())
