"""Frozen public evidence split for an operator-only pattern diagnostic."""

from .challenges import fingerprint
from .discovery import CORPUS

# The archived summaries are historical records. Each publisher stays in one split.
DISCOVERY = {
    "N1": ("Apple", "apple25"),
    "N2": ("PlayStation", "ps25"),
    "N3": ("RAVE", "284b24be79598793"),
    "N4": ("Decaf Coffee Club", "97a431bc0bda7103"),
}
TRANSFER = {
    "H1": ("Royal Mail", "rm10"),
    "H2": ("Lost Sheep Coffee", "cc94787c9483b89e"),
    "H3": ("Grind", "a6da40ec09791d74"),
    "H4": ("Roastworks", "2ec35fa2ee4e0f50"),
}
CLAIMS = {
    "a": ("H1", "A 2 kg medium parcel at the counter can go first class for £5.09."),
    "b": ("H2", "The cheaper of the two listed mixes includes no Decaf pods."),
    "c": (
        "H3",
        "The buyer says only that their machine is made by Sage. This identifies it as a compatible model.",
    ),
    "d": (
        "H4",
        "The note establishes which process was actually used for the decaf beans in a buyer’s batch.",
    ),
    "e": ("H2", "The £31 mix can be ordered now according to its variant selector."),
    "f": (
        "H1",
        "Sending two separate 2 kg small parcels second class at the counter costs less than sending both first class by £2.20 in total.",
    ),
    "g": (
        "H4",
        "The product story and specification consistently identify just one decaffeination process.",
    ),
    "h": ("H3", "The note expressly says that a built-in machine cannot run these pods."),
}
VERDICTS = ("supports", "contradicts", "insufficient")


def split(data):
    if fingerprint(data) != CORPUS:
        raise ValueError("Archive changed.")
    index = {doc["id"]: doc for doc in data["documents"]}

    def group(entries):
        return {
            key: {
                "publisher": publisher,
                **{k: index[ref][k] for k in ("date", "text", "url", "title", "market")},
            }
            for key, (publisher, ref) in entries.items()
        }

    discovery, transfer = group(DISCOVERY), group(TRANSFER)
    _separate(discovery, transfer)
    return discovery, transfer


def _separate(discovery, transfer):
    for field in ("publisher", "url", "text"):
        if {d[field] for d in discovery.values()} & {d[field] for d in transfer.values()}:
            raise ValueError("Overlapping discovery and evaluation evidence.")


def examples(transfer):
    return {key: {"claim": claim, "note": transfer[ref]} for key, (ref, claim) in CLAIMS.items()}


def _text(result, *keys):
    return all(
        isinstance(result[k], str) and result[k].strip() and len(result[k]) <= 400 for k in keys
    )


def valid_discovery(state, result):
    if (
        not isinstance(result, dict)
        or set(result) != {"route", "lesson", "boundary", "test", "citations"}
        or not _text(result, "lesson", "boundary", "test")
        or not isinstance(result["citations"], list)
    ):
        return False
    seen = set()
    for ref in result["citations"]:
        if (
            not isinstance(ref, dict)
            or set(ref) != {"source", "quote"}
            or not _text(ref, "source", "quote")
        ):
            return False
        source = ref["source"]
        if source in seen or source not in state or ref["quote"] not in state[source]["text"]:
            return False
        seen.add(source)
    return (result["route"] == "none" and not seen) or (
        result["route"] == "candidate" and len({state[k]["publisher"] for k in seen}) >= 2
    )


def valid_transfer(state, result):
    return (
        isinstance(result, dict)
        and set(result) == {"verdict", "reason", "quote", "applies"}
        and result["verdict"] in VERDICTS
        and _text(result, "reason", "quote")
        and result["quote"] in state["note"]["text"]
        and result["applies"] in (("yes", "no") if state["candidate"] else ("no",))
    )


def candidate(result):
    if not result or result["route"] != "candidate":
        return None
    return {field: result[field] for field in ("lesson", "boundary", "test")}


def consensus(reviews, examples, handoffs):
    if set(reviews) != {"x", "y"}:
        raise ValueError("Two blind reviews required.")
    labels = {}
    for group, cases, choices in (
        ("claims", examples, VERDICTS),
        ("handoffs", handoffs, ("skip", "case", "pattern", "challenge")),
    ):
        if not cases:
            continue
        labels[group] = {}
        for reviewer in reviews.values():
            if set(reviewer[group]) != set(cases):
                raise ValueError("Review incomplete.")
            for key, value in reviewer[group].items():
                if not _text(value, "reason") or value["verdict"] not in choices:
                    raise ValueError("Invalid review.")
                if group == "claims" and (
                    not _text(value, "quote") or value["quote"] not in examples[key]["note"]["text"]
                ):
                    raise ValueError("Missing review evidence.")
        for key in cases:
            left, right = [reviewer[group][key]["verdict"] for reviewer in reviews.values()]
            labels[group][key] = left if left == right else None
    return labels


COFFEE_CLAIMS = {
    "i": ("H1", "A Vertuo owner can use these capsules because the machine is a Nespresso."),
    "j": (
        "H1",
        "The note proves that Expert machines are technically incapable of taking the capsules.",
    ),
    "k": ("H2", "The Trio listing establishes how many decaffeinated capsules come in the pack."),
    "l": ("H3", "The £31 mix includes exactly one decaf pod for every two other pods."),
}


def coffee_split(data, cases):
    learning, testing = split(data)

    def note(i, j, publisher):
        source = cases[i]["sources"][j]
        return {
            "text": source["passage"],
            "url": source["source"].split("?")[0],
            "date": "2026-12-28",
            "title": cases[i]["product"],
            "market": "GB",
            "publisher": publisher,
        }

    left = {
        "N1": note(0, 0, "Grind"),
        "N2": note(1, 0, "Owens"),
        "N3": note(2, 0, "The Coffee Pod"),
        "N4": learning["N3"],
    }
    right = {"H1": note(9, 1, "Roastworks"), "H2": note(5, 0, "Roastworks"), "H3": testing["H2"]}
    _separate(left, right)
    return left, {
        k: {"claim": claim, "note": right[ref]} for k, (ref, claim) in COFFEE_CLAIMS.items()
    }


def grade_transfer(notes, tests, labels, calls, assessments):
    discoveries = {c["case"]: c["result"] for c in calls if c["stage"] == "discover"}
    candidates = {k for k, r in discoveries.items() if candidate(r)}
    if set(assessments) != candidates:
        raise ValueError("Review every proposed idea before interpreting transfer.")
    results = {"alone": {}, **{k: {} for k in discoveries if k in candidates}}
    for call in calls:
        if call["stage"] == "transfer":
            results[call["arm"]][call["case"]] = call["result"]
    agreed = {k: v for k, v in labels.items() if v}

    def correct(arm):
        return {k for k, v in agreed.items() if (results[arm][k] or {}).get("verdict") == v}

    base = correct("alone")
    scores = {}
    for key, predictions in results.items():
        match = correct(key)
        scores[key] = {
            "exact": len(match),
            "total": len(agreed),
            "corrected": sorted(match - base),
            "regressed": sorted(base - match),
            "errors": sorted(set(agreed) - match),
            "failed": sorted(k for k, v in predictions.items() if not v),
        }
        if key == "alone":
            continue
        reviews = assessments[key]
        if set(reviews) != {"x", "y"}:
            raise ValueError("Missing discovery assessment.")
        a, b = [set(review["applicable"]) for review in reviews.values()]
        if (a | b) - tests.keys():
            raise ValueError("Invalid test reference.")
        relevant = a & b
        applied = {k for k, r in predictions.items() if r and r["applies"] == "yes"}
        grounded = all(
            all(r[f] is True for f in ("grounded", "bounded", "testable")) for r in reviews.values()
        )
        scores[key].update(
            grounded=grounded,
            applicable=sorted(relevant),
            disputed=sorted(a ^ b),
            applied=sorted(applied),
            overreach=sorted(applied - (a | b)),
            missed=sorted(relevant - applied),
            improved_in_scope=sorted((match - base) & relevant & applied),
        )
    return {
        "notes": notes,
        "examples": tests,
        "reference": labels,
        "discoveries": discoveries,
        "assessments": assessments,
        "results": results,
        "scores": scores,
    }
