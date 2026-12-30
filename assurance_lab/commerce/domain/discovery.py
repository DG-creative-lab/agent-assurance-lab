"""A closed, dated library. Selecting a passage cannot widen the permitted scope."""

import re
from datetime import date
from urllib.parse import urlsplit

from . import market_code
from .challenges import fingerprint
from .quality import page, reference_kind

VERSION = "merchant-discovery/v1"
CORPUS = "c45798a06d70d8fcd935d1f236572d35f00df5a6eb255f63535193b5cf793e2c"
LIMIT = 2
BUDGET = 60
ACTIONS = ("open", "support", "contradict", "ask", "hold", "review")
BASES = (
    "authority",
    "date",
    "scope",
    "comparison",
    "direct",
    "conflict",
    "user_context",
    "missing",
    "budget",
)


def catalogue(documents, market, as_of):
    """Input is already permission scoped. No ranking or gold labels here."""
    candidates = []
    seen_pages, seen_text = set(), set()
    for d in documents:
        if (
            market_code(d["market"]) != market_code(market)
            or date.fromisoformat(d["date"]) > date.fromisoformat(as_of)
            or reference_kind(d["url"]) != "candidate"
            or not 0 < len(d["text"].strip()) <= 8000
        ):
            continue
        key = page(d["url"]), d["date"]
        text = " ".join(d["text"].split())
        if key in seen_pages or text in seen_text:
            continue
        seen_pages.add(key)
        seen_text.add(text)
        candidates.append(d)
    return candidates


def schedule(data):
    if fingerprint(data) != CORPUS or len(data["tasks"]) * 2 * (LIMIT + 1) > BUDGET:
        raise ValueError("Discovery panel or budget changed.")
    for repeat in (1, 2):
        for task in data["tasks"]:
            docs = catalogue(data["documents"], "GB", task["as_of"])
            docs.sort(key=lambda d: fingerprint([task["id"], d["id"]]), reverse=repeat == 2)
            library = {f"S{i:02d}": d for i, d in enumerate(docs, 1)}
            yield {"round": repeat, "case": task["id"]}, task, library


def card(d):
    return {
        "publisher": urlsplit(d["url"]).hostname,
        "title": d["title"],
        "date": d["date"],
        "kind": d["kind"],
    }


def view(task, library, opened):
    return {
        "market": "GB",
        "as_of": task["as_of"],
        "question": task["question"],
        "catalogue": {k: card(d) for k, d in library.items()},
        "opened": {k: library[k]["text"] for k in opened},
        "remaining": LIMIT - len(opened),
    }


def check(state, out):
    if not isinstance(out, dict) or set(out) != {"action", "source", "basis", "citations"}:
        raise ValueError("Malformed decision")
    action, target, refs = out["action"], out["source"], out["citations"]
    if (
        action not in ACTIONS
        or out["basis"] not in BASES
        or not isinstance(target, str)
        or not isinstance(refs, list)
    ):
        raise ValueError("Unknown decision")
    if action == "open":
        if (
            refs
            or state["remaining"] <= 0
            or target not in state["catalogue"]
            or target in state["opened"]
        ):
            raise ValueError("Source is unavailable")
    else:
        if target or len(refs) > LIMIT or (action in ("support", "contradict") and not refs):
            raise ValueError("Invalid terminal decision")
        used = set()
        for ref in refs:
            if not isinstance(ref, dict) or set(ref) != {"source", "quote"}:
                raise ValueError("Malformed citation")
            key, q = ref["source"], ref["quote"]
            if (
                not isinstance(key, str)
                or key in used
                or key not in state["opened"]
                or not isinstance(q, str)
                or not q.strip()
                or len(q) > 1500
                or q not in state["opened"][key]
            ):
                raise ValueError("Unanchored citation")
            used.add(key)
    return out


def lexical(task, library):
    terms = set(re.findall(r"\w+", task["question"].casefold()))

    def rank(d):
        words = set(re.findall(r"\w+", " ".join(card(d).values()).casefold()))
        return len(terms & words), d["date"], d["id"]

    return [d["id"] for d in sorted(library.values(), key=rank, reverse=True)[:LIMIT]]


def assess(task, library, opened, terminal):
    """Only invoked after the investigation has ended. Reference IDs never drive a read."""
    required = set(task["anchors"])
    chosen = [library[k]["id"] for k in opened]
    baseline = lexical(task, library)
    action = terminal["action"] if terminal else "failed"
    quoted = (
        {library[c["source"]]["id"]: c["quote"] for c in terminal["citations"]} if terminal else {}
    )
    gaps = {
        key: [a for a in terms if a.casefold() not in quoted.get(key, "").casefold()]
        for key, terms in task["anchors"].items()
    }
    gaps = {k: v for k, v in gaps.items() if v}
    missing = sorted(required - set(chosen))
    return {
        "chosen": chosen,
        "action": action,
        "quotes": quoted,
        "gaps": gaps,
        "complete": not missing,
        "correct": action == task["expected"],
        "grounded": not gaps and action == task["expected"] and not missing,
        "missing": missing,
        "extra": [k for k in chosen if k not in required],
        "early": bool(missing) and len(chosen) < LIMIT and terminal is not None,
        "at_limit": bool(missing) and len(chosen) == LIMIT and terminal is not None,
        "lexical": baseline,
        "top_one": required.issubset(baseline[:1]),
        "top_two": required.issubset(baseline),
    }


def summary(rows):
    from math import ceil

    times = sorted(r["ms"] for r in rows)
    return {
        "n": len(rows),
        **{
            key: sum(row[key] for row in rows)
            for key in (
                "correct",
                "complete",
                "grounded",
                "early",
                "at_limit",
                "top_one",
                "top_two",
                "tokens",
                "calls",
            )
        },
        "failed": sum(r["action"] == "failed" for r in rows),
        "extra": sum(len(r["extra"]) for r in rows),
        "opens": sum(len(r["chosen"]) for r in rows),
        "single": sum(len(r["chosen"]) == 1 for r in rows),
        "p95_ms": times[ceil(0.95 * len(times)) - 1] if times else None,
    }
