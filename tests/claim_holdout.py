"""Paired transfer study. Run with python -B -m tests.claim_holdout."""

import csv
import json
from datetime import date
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from assurance_lab.commerce.domain import claim_change
from assurance_lab.commerce.domain.quality import check_citation
from assurance_lab.commerce.domain.source_change import POLICY
from assurance_lab.projects.application import review_evidence
from tests.source_benchmark import Replay, panels, roster, routing, score

DAY = date(2026, 12, 30)
PRICES = Path(__file__).with_name("claim_prices.csv")
PANEL = "9a4bb86c781256a4c909ad4917beed4df52996eb71b57a6b733291dd22bff0db"
POLICY_HASH = "85573c8e191743c64fc4692d711e695eaabac4844b8de053335bdf69af8e852f"


def inputs():
    if sha256(Path(claim_change.__file__).read_bytes()).hexdigest() != POLICY_HASH:
        raise ValueError("Claim policy changed. Version the next study separately.")
    if sha256(PRICES.read_bytes()).hexdigest() != PANEL:
        raise ValueError("The fixed product panel changed.")
    with PRICES.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            product = row["product"]
            claim = f"{product} costs £{row['reference']}."
            page = {"product": product, "url": row["url"], "captured": str(DAY), "text": claim}
            for style in ("compact", "context"):
                for amount in (row["reference"], row["advertised"]):
                    note = f"{product} is £{amount}."
                    if style == "context":
                        note += f" The seller is {row['seller']}."
                    yield row, style, amount, page, note


def observe(root, index, page, note):
    claim, citation = page["text"], page["url"]
    capture = {"market": "GB", "citations": [citation], "answer": claim, "surface": "Replay"}
    run = Replay(root, f"pair-{index}", {"case": capture}, day=DAY)
    _, tasks = run.upload(page)
    run.write("acknowledge-source", **tasks[0])
    file = run.store.read(run.project)["files"][0]["id"]
    fields = {
        "claim": claim,
        "citation": citation,
        "file": file,
        "quote": claim,
        "verdict": "supports",
    }
    saved = review_evidence(
        run.project,
        run.store,
        lambda: "offline",
        "cite",
        {"id": "case", "revision": run.revision, "review": fields},
        lambda capture, files, fields: check_citation(capture, files, fields, DAY),
    )
    run.revision = saved["state"]["revision"]
    status, tasks = run.upload({**page, "text": note})
    event = run.store.read(run.project)["source_checks"][-1]
    if status != "changed" or tasks != [{"case": "case", "event": event["id"]}]:
        raise AssertionError("Missing or duplicated reminder")
    impact = event["impacts"]["case"]
    return {"note": note, "priority": impact["priority"], "reason": impact["claims"][0]["reason"]}


def metrics(rows):
    changed = {i for i, r in enumerate(rows) if r["changed"]}
    review = {i for i, r in enumerate(rows) if r["priority"] == "review"}
    return dict(score(changed, review), stable_watch=len(rows) - len(changed | review))


def run():
    cases = list(inputs())
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        decisions = [observe(root, i, p, n) for i, (_, _, _, p, n) in enumerate(cases)]
        pages, pairs = panels()
        captures, targets = roster(pages)
        discovery, _ = routing(root, pages, pairs, captures, targets, "discovery")

    # Score from source amounts after the project has made all decisions.
    products, rows = {}, []
    for (row, style, amount, page, _), result in zip(cases, decisions, strict=True):
        changed = Decimal(amount) != Decimal(row["reference"])
        product = products.setdefault(row["url"], dict(**row, claim=page["text"], trials=[]))
        trial = dict(style=style, **result, changed=changed)
        product["trials"].append(trial)
        rows.append(trial)
    return {
        "day": str(DAY),
        "policy": claim_change.VERSION,
        "policy_sha256": POLICY_HASH,
        "panel_sha256": PANEL,
        "products": list(products.values()),
        "overall": metrics(rows),
        "styles": {
            s: metrics([r for r in rows if r["style"] == s]) for s in ("compact", "context")
        },
        "routing": {"policy": POLICY, **discovery},
    }


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2))
