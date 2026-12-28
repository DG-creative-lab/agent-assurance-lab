"""Read only existing benchmark measurements. No provider, model or project writes."""

import csv
import json
from collections import Counter

from tests.shopping_comparison import DOCS, read_study


def audit():
    study = read_study()
    with (DOCS / "uk-shopping-quality.csv").open(encoding="utf-8") as stream:
        reviewed = list(csv.DictReader(stream))
    expected = {
        (name, *slot)
        for name, series in study.items()
        for slot, row in series.items()
        if row["status"] == "observed"
    }
    totals = Counter()
    for review in reviewed:
        name = review["series"]
        slot = int(review["question_id"]), int(review["repeat"])
        expected.remove((name, *slot))
        source = study[name][slot]
        statuses = {k: int(review[k]) for k in ("candidate", "navigation", "nonproduction")}
        if sum(statuses.values()) != int(source["links"]):
            raise ValueError("Reference counts changed")
        totals.update(statuses)
        totals["cleaned"] += review["cleaned"] == "True"
        totals["mentions_changed"] += review["mention"] != source["mention"]
    if expected:
        raise ValueError("Missing saved answer from replay")
    return {"reviewed": len(reviewed), **totals}


def mixed_pack():
    """Discovery and prompted fit were different questions. Preserve missing data."""
    result = {}
    for q in (3, 7):
        rows = [series[q, repeat] for series in read_study().values() for repeat in (1, 2)]
        observed = [r for r in rows if r["status"] == "observed"]
        result[q] = {
            "mentions": sum(r["mention"] == "True" for r in observed),
            "retained": len(observed),
            "unknown": len(rows) - len(observed),
        }
    return result


if __name__ == "__main__":
    print(json.dumps({"replay": audit(), "mixed_pack": mixed_pack()}, indent=2))
