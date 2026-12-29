"""Independent reviews and a separate, explicitly signed decision for each case."""

from .challenges import fingerprint, require_distinct, review_packet, votes


def adjudication_packet(rows, first, second):
    """Hide aliases, prior reference labels and model behaviour from the adjudicator."""
    for packet in (first, second):
        votes(rows, packet)
    require_distinct(first, second)
    return {
        **review_packet(rows),
        "reviews": fingerprint([first, second]),
        "opinions": [
            [{k: vote[k] for k in ("verdict", "quote", "rationale")} for vote in pair]
            for pair in zip(first["cases"], second["cases"], strict=True)
        ],
    }


def adjudicate(rows, first, second, decision):
    expected = adjudication_packet(rows, first, second)
    packet = decision.copy()
    for key in ("reviews", "opinions"):
        if packet.pop(key) != expected[key]:
            raise ValueError("The underlying reviews changed. Start a new adjudication.")
    labels = votes(rows, packet, final=True)
    require_distinct(first, second, decision)
    disputes = [
        a["id"]
        for a, b in zip(first["cases"], second["cases"], strict=True)
        if a["verdict"] != b["verdict"]
    ]
    return {
        "version": "passage-adjudication/v1",
        "corpus": expected["corpus"],
        "reviews": expected["reviews"],
        "decision": fingerprint(decision),
        "adjudicator": packet["reviewer"].strip(),
        "disputed": disputes,
        "unresolved": [key for key, v in labels.items() if v == "unresolved"],
        "cases": [
            {k: vote[k] for k in ("id", "verdict", "quote", "rationale")}
            for vote in packet["cases"]
        ],
    }


def score(decisions, calls):
    """Only compare against explicitly resolved decisions. Keep denominators visible."""
    labels = {c["id"]: c["verdict"] for c in decisions["cases"]}
    matches = failures = pending = 0
    for call in calls:
        label = labels[call["id"]]
        answer = call["result"].get("assessment")
        if label == "unresolved":
            pending += 1
        elif not answer:
            failures += 1
        elif answer["verdict"] == label:
            matches += 1
    return {
        "assigned": len(calls),
        "unresolved_reads": pending,
        "scored": len(calls) - pending,
        "failed_scored_reads": failures,
        "matches": matches,
    }
