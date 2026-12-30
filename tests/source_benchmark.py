"""Offline source-change benchmark. Only public notes and sanitised citation shapes enter it."""

import csv
import json
from collections import Counter
from datetime import date
from math import ceil
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter_ns
from urllib.parse import urlsplit

from assurance_lab.commerce.domain.repeatability import schedule
from assurance_lab.commerce.domain.source_change import BASELINE, SourceMonitor
from assurance_lab.contracts import Project
from assurance_lab.projects.adapters.directory import Directory
from assurance_lab.projects.application import change, create
from assurance_lab.projects.domain import lab
from assurance_lab.projects.domain.observations import digest
from tests.merchant_study import CASES, ROOT
from tests.shopping_comparison import DOCS, read_study

DAY = date(2026, 12, 29)
VERSION = "uk-source-replay/v1"
# The public roster retains query shape, with opaque values replaced and no answer text.
QUERY = {
    "utm": "?utm_source=sample",
    "google": "?googsrc=ai-uk",
    "search": "?googsrc=ai-uk&srsltid=sample",
    "variant": "?variant=example&utm_source=sample",
    "localised": "?country=GB&currency=GBP&googsrc=ai-uk&srsltid=sample&utm_campaign=a&utm_content=b&utm_medium=c&utm_source=d&variant=example",
}
# Reference judgements for page discovery only. A variant needs separate evidence.
GENERIC = {"utm", "google", "search"}
# New notes from the second public-page read. Limit the comparison to the same named facts.
RECHECKS = {
    "grind": (
        "Blend choices and process",
        "Grind lists Dark Decaf and House Decaf. It uses the sugarcane method.",
    ),
    "owens": (
        "Machine fit",
        "Owens Swiss Water decaf works with Nespresso Original Line and excludes Vertuo.",
    ),
    "box": (
        "Decaf quantity",
        "Of the 50 capsules in the mixed pack, five are organic Swiss Water decaf.",
    ),
    "trio": ("Trio price", "Roastworks lists its Taster Trio for £16."),
    "range": (
        "Bundle prices",
        "The capsule collection prices Taster Trio at £16 and Single Origin Trio at £17.",
    ),
    "colombia": ("Pack options", "Decaf Colombia shows two pack options, 10 and 60."),
}


def update(key, page, pairs):
    if key == "rave":
        return page_for(pairs["Unit price and pack size"]["extended"])
    return {**page, "text": RECHECKS[key][1], "captured": str(DAY)}


def panels():
    rows = json.loads((ROOT / "merchant-repeats.json").read_text(encoding="utf-8"))
    schedule(rows)  # Reject edits to the frozen public panel.
    pairs = {}
    for row in rows:
        if row["stage"] != "prior":
            pairs.setdefault(row["topic"], {})[row["stage"]] = row
    pages = {}
    for case in CASES:
        for source in case["sources"]:
            key = source["file"]
            if key in RECHECKS:
                pages[key] = {
                    "url": source["source"].partition("?")[0],
                    "product": case["product"],
                    "text": source["passage"],
                    "captured": "2026-12-28",
                }
    rave = pairs["Unit price and pack size"]["short"]
    pages["rave"] = page_for(rave)
    return pages, pairs


def page_for(row):
    data = row["input"]
    return {
        "url": row["source"],
        "product": data["product"],
        "text": data["passage"],
        "captured": data["captured"],
    }


def roster(pages):
    observed = {
        (name, *slot)
        for name, series in read_study().items()
        for slot, r in series.items()
        if r["status"] == "observed"
    }
    captures, targets = {}, {key: set() for key in pages}
    with (DOCS / "uk-source-routes.csv").open(encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            slot = row["series"], int(row["question_id"]), int(row["repeat"])
            observed.remove(slot)
            case = "-".join(map(str, slot))
            links = []
            for pair in row["links"].split():
                key, kind = pair.split("/")
                links.append(pages[key]["url"] + QUERY[kind])
                if kind in GENERIC:
                    targets[key].add(case)
            captures[case] = {"market": "GB", "citations": links}
    if observed:
        raise ValueError("Incomplete answer roster")
    return captures, targets


def discovery_candidate(url):
    """Study-only alternative. Restrict shortcuts to the observed tracking shapes."""
    parts = urlsplit(url)
    if "?" + parts.query == QUERY["google"] or (
        parts.query.startswith("googsrc=ai-uk&srsltid=") and parts.query.count("&") == 1
    ):
        return parts._replace(query="").geturl()
    return url


def score(expected, found):
    tp = len(expected & found)
    return {
        "tp": tp,
        "missed": len(expected - found),
        "extra": len(found - expected),
        "precision": round(tp / len(found), 4) if found else None,
        "recall": round(tp / len(expected), 4) if expected else None,
    }


def record(page, day=DAY):
    return (
        f"Record: web\nSource: {page['url']}\nMarket: GB\nProduct: {page['product']}\n"
        f"Captured: {page['captured']}\nReview_by: {day}\n\n{page['text']}"
    )


def forbidden(*args, **kwargs):
    raise AssertionError("This replay must not run an investigation or model.")


class Replay:
    """Seed the minimum citation projection, then exercise the real project write and inbox."""

    def __init__(self, root, name, captures, *, day=DAY, discovery=True):
        self.store = Directory(root)
        self.project = Project("benchmark", name)
        state = create(self.store, self.project, name, "")
        state["artefacts"] = [
            {"id": case, "kind": "investigation", "data": {"capture": capture}}
            for case, capture in captures.items()
        ]
        state["revision"] = self.revision = 2
        self.store.commit(self.project, state, 1)
        self.monitor = SourceMonitor(day, discovery=discovery)
        self.times = []

    def write(self, action, **fields):
        result = change(
            self.project,
            self.store,
            lambda _: "offline",
            forbidden,
            forbidden,
            action,
            {"revision": self.revision, **fields},
            monitor=self.monitor,
        )
        self.revision = result["state"]["revision"]

    def upload(self, page):
        start = perf_counter_ns()
        self.write("upload", name="page.txt", text=record(page, self.monitor.today))
        state = self.store.read(self.project)
        pending = lab.pending(state, self.monitor.eligible(state["files"]))
        latest = state["source_checks"][-1]
        event = lab.history(state)[0]
        if event["id"] != latest["id"] or event["usage"]["requests"] != 0:
            raise AssertionError("Missing offline event")
        self.times.append(perf_counter_ns() - start)
        return latest["outcome"], pending


def routing(root, pages, pairs, captures, targets, mode):
    if mode not in {"baseline", "candidate", "discovery"}:
        raise ValueError("Unknown routing study")
    if mode == "candidate":
        captures = {
            k: {**c, "citations": [discovery_candidate(u) for u in c["citations"]]}
            for k, c in captures.items()
        }
    run = Replay(root, mode, captures, discovery=mode == "discovery")
    expected, found, breakdown = set(), set(), []
    for key, page in pages.items():
        status, pending = run.upload(page)
        if status not in ("first", "unmatched"):
            raise AssertionError("Expected a first page")
        status, pending = run.upload(update(key, page, pairs))
        if status not in ("changed", "unmatched"):
            raise AssertionError("Expected a changed note or an unmatched page")
        state = run.store.read(run.project)
        first, revised = state["source_checks"][-2:]
        actual = {r["case"] for r in pending if r["event"] == revised["id"]}
        if mode == "discovery":
            hints = set(revised.get("discovery_only", []))
            if hints != set(first.get("discovery_only", [])) or not hints <= actual:
                raise AssertionError("Inconsistent discovery reminders")
        if any(r["event"] == first["id"] for r in pending):
            raise AssertionError("Old reminder survived the revision")
        expected.update((key, case) for case in targets[key])
        found.update((key, case) for case in actual)
        breakdown.append(
            {
                "page": key,
                "url": page["url"],
                "expected": len(targets[key]),
                "queued": len(actual),
                "misses": sorted(targets[key] - actual),
                "extras": sorted(actual - targets[key]),
            }
        )
        if mode == "discovery":
            breakdown[-1]["hints"] = sorted(hints)
    return {
        "score": score(expected, found),
        "answers": len({case for _, case in found}),
        "pages": breakdown,
    }, run.times


def revisions(root, pages, pairs):
    examples = []
    for key, (topic, text) in RECHECKS.items():
        before = pages[key]
        examples.append((topic, before, {**before, "text": text, "captured": str(DAY)}, False))
    for topic, pair in pairs.items():
        examples.append((topic, page_for(pair["short"]), page_for(pair["extended"]), True))
    results = []
    expected, found = set(), set()
    for i, (topic, before, after, material) in enumerate(examples):
        # Separate the two panels even where they use the same merchant page.
        case = str(i)
        replay = Replay(
            root, "revision-" + case, {case: {"market": "GB", "citations": [before["url"]]}}
        )
        initial, tasks = replay.upload(before)
        if initial != "first" or len(tasks) != 1:
            raise AssertionError("Missing initial review")
        replay.write("acknowledge-source", **tasks[0])
        outcome, pending = replay.upload(after)
        if material:
            expected.add(case)
        if pending:
            found.add(case)
        duplicate, again = replay.upload(after)
        if duplicate != "duplicate" or again != pending:
            raise AssertionError("Duplicate created or displaced a review")
        results.append(
            {
                "topic": topic,
                "before": before,
                "after": after["text"],
                "material": material,
                "outcome": outcome,
                "queued": bool(pending),
            }
        )
    return {"score": score(expected, found), "cases": results, "duplicates": len(results)}


def benchmark():
    pages, pairs = panels()
    captures, targets = roster(pages)
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        baseline, times = routing(root, pages, pairs, captures, targets, "baseline")
        alternative, _ = routing(root, pages, pairs, captures, targets, "candidate")
        changes = revisions(root, pages, pairs)
    report = {
        "protocol": VERSION,
        "policy": BASELINE,
        "day": str(DAY),
        "inputs": digest([pages, pairs, captures, RECHECKS]),
        "answers": len(captures),
        "target_answers": len(set().union(*targets.values())),
        "channels": dict(Counter(case.split("-")[0] for case in captures)),
        "baseline": baseline,
        "candidate": alternative,
        "revisions": changes,
    }
    return report, times


if __name__ == "__main__":
    from sys import argv

    report, times = benchmark()
    if argv[1:] == ["--record"]:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(
            json.dumps(
                {key: report[key]["score"] for key in ("baseline", "candidate", "revisions")}
            )
        )
        print(
            "Local upload to inbox (ms), n =",
            len(times),
            "p95 =",
            round(sorted(times)[ceil(0.95 * len(times)) - 1] / 1e6, 2),
        )
