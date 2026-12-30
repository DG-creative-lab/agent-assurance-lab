"""Replay claim priority on the same twelve note pairs with frozen prior references."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from assurance_lab.commerce.domain.claim_change import VERSION
from assurance_lab.projects.domain.observations import digest
from tests.source_benchmark import ROOT, Replay, panels, score

# Authored claims for the six named rechecks, with the original note as the excerpt.
CLAIMS = {
    "grind": "House Decaf and Dark Decaf use the sugarcane process.",
    "owens": "Owens decaf fits Original Line but excludes Vertuo.",
    "box": "The mixed box contains five decaf capsules.",
    "trio": "Roastworks Taster Trio costs £16.",
    "range": "The Taster Trio is £16 and the Single Origin Trio is £17.",
    "colombia": "Decaf Colombia has size options of 10 and 60.",
}


def run():
    original = json.loads((ROOT / "source-benchmark.json").read_text(encoding="utf-8"))
    readings = json.loads((ROOT / "merchant-repeat-run.json").read_text(encoding="utf-8"))[
        "report"
    ]["rows"]
    pages, pairs = panels()
    claims = {p["url"]: CLAIMS[k] for k, p in pages.items() if k in CLAIMS}
    rows = []
    with TemporaryDirectory() as root:
        for i, example in enumerate(original["revisions"]["cases"]):
            topic, before = example["topic"], example["before"]
            url = before["url"]
            if topic in pairs:
                short = pairs[topic]["short"]
                claim = short["input"]["claim"]
                read = next(r for r in readings if r["id"] == short["id"] and r["round"] == 1)
                assessment = read["result"]["assessment"]
                origin = "Recorded reader"
            else:
                claim = claims[url]
                assessment = {"quote": before["text"], "verdict": "supports"}
                origin = "Authored reference"
            case = str(i)
            capture = {"market": "GB", "citations": [url], "answer": claim, "surface": "Replay"}
            replay = Replay(Path(root), "claim-" + case, {case: capture})
            _, tasks = replay.upload(before)
            replay.write("acknowledge-source", **tasks[0])
            state = replay.store.read(replay.project)
            file = state["files"][0]
            if assessment["quote"] not in before["text"]:
                raise ValueError("Prior reading was for different evidence.")
            state["citation_checks"] = [
                {
                    "id": "read",
                    "artefact": case,
                    "status": "assessed",
                    "approved": "2026-12-29T00:00:00+00:00",
                    "assessment": assessment,
                    "plan": {
                        "claim": claim,
                        "citation": url,
                        "file": file["id"],
                        "answer_revision": digest(state["artefacts"][0]["data"]),
                        "file_revision": digest(file["text"]),
                    },
                }
            ]
            state["revision"] += 1
            replay.store.commit(replay.project, state, replay.revision)
            replay.revision += 1
            _, tasks = replay.upload(
                {**before, "captured": original["day"], "text": example["after"]}
            )
            event = replay.store.read(replay.project)["source_checks"][-1]
            if tasks != [{"event": event["id"], "case": case}]:
                raise AssertionError("A shadow priority must never drop a reminder.")
            impact = event["impacts"][case]
            rows.append(
                {
                    "topic": topic,
                    "origin": origin,
                    "claim": claim,
                    "priority": impact["priority"],
                    "reason": impact["claims"][0]["reason"],
                }
            )
    # Labels are read only after all priorities have been recorded.
    target = {r["topic"] for r in original["revisions"]["cases"] if r["material"]}
    proposed = {r["topic"] for r in rows if r["priority"] == "review"}
    return {
        "policy": VERSION,
        "source": digest(original),
        "rows": rows,
        "score": score(target, proposed),
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, ensure_ascii=False))
