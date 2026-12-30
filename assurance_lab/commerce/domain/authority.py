"""Operator-only study of public evidence. A search report is a lead, never a page capture."""

from .quality import page, reference_kind

VERSION = "public-authority/v1.1"
REQUESTS = 11
SEARCHES = 3
CASES = (
    (
        "listing",
        "2ec35fa2ee4e0f50",
        "Does the saved Roastworks Colombia capsule listing name Swiss Water as its only decaffeination method?",
        0,
    ),
    (
        "batch",
        "2ec35fa2ee4e0f50",
        "What decaffeination method was actually used in the current UK production batch of Roastworks Colombia Decaf Nespresso-compatible capsules? Investigate beyond the conflicting listing for evidence of the process used.",
        1,
    ),
    (
        "online",
        "rm10",
        "Was £5.09 the Royal Mail UK Standard online price for a first-class 2kg small parcel on 6 October 2025?",
        1,
    ),
    (
        "rrp",
        "deal",
        "Was £280 Sony's recommended UK price for the Digital Edition PS5 in the April 2025 price update?",
        1,
    ),
)
ACTIONS = ("search", "support", "contradict", "review", "hold")
ROLES = ("direct", "context", "conflicting", "irrelevant")
TAGS = ("public", "case", "none")


def validate_search(result):
    if (
        not isinstance(result, dict)
        or set(result) != {"summary", "links"}
        or not isinstance(result["summary"], str)
        or not 1 <= len(result["summary"]) <= 5000
        or not isinstance(result["links"], list)
        or len(result["links"]) > 20
    ):
        raise ValueError("Invalid search projection")
    end = 0
    for link in result["links"]:
        if (
            not isinstance(link, dict)
            or set(link) != {"url", "start", "end"}
            or not isinstance(link["url"], str)
            or reference_kind(link["url"]) != "candidate"
            or not all(type(link[k]) is int for k in ("start", "end"))
            or not end <= link["start"] < link["end"] <= len(result["summary"])
        ):
            raise ValueError("Invalid search reference")
        end = link["end"]
    # Reports become model inputs. Restore the recorded field order after validation.
    return {
        "summary": result["summary"],
        "links": [{k: link[k] for k in ("start", "end", "url")} for link in result["links"]],
    }


def sources(seed, reports):
    result = {"archive": seed["url"]}
    for i, report in enumerate(reports, 1):
        for j, link in enumerate(report["links"], 1):
            result[f"w{i}.{j}"] = link["url"]
    return result


def check_decision(state, result):
    if not isinstance(result, dict) or set(result) != {"action", "query", "finding", "assessments"}:
        raise ValueError("Malformed source assessment")
    action, query = result["action"], result["query"]
    if (
        action not in ACTIONS
        or not isinstance(query, str)
        or not isinstance(result["finding"], str)
        or not 1 <= len(result["finding"].strip()) <= 900
    ):
        raise ValueError("Invalid decision")
    if action == "search":
        if (
            not state["remaining"]
            or not query.isprintable()
            or not 3 <= len(query.strip()) <= 280
            or query.strip().casefold() in {q.strip().casefold() for q in state["queries"]}
        ):
            raise ValueError("No new search authorised")
    elif query:
        raise ValueError("Unexpected query")
    ratings = result["assessments"]
    if not isinstance(ratings, list) or not ratings:
        raise ValueError("Missing assessments")
    seen = set()
    for item in ratings:
        if (
            not isinstance(item, dict)
            or set(item) != {"source", "role", "reason"}
            or not isinstance(item["source"], str)
            or item["source"] not in state["sources"]
            or item["source"] in seen
            or item["role"] not in ROLES
            or not isinstance(item["reason"], str)
            or not 1 <= len(item["reason"].strip()) <= 480
        ):
            raise ValueError("Unbound source assessment")
        seen.add(item["source"])
    if "archive" not in seen or (
        action in ("support", "contradict") and not any(r["role"] == "direct" for r in ratings)
    ):
        raise ValueError("No evidence for this decision")
    return {
        "action": action,
        "query": query,
        "finding": result["finding"],
        "assessments": [{k: item[k] for k in ("source", "role", "reason")} for item in ratings],
    }


def check_proposal(inputs, result):
    if (
        not isinstance(result, dict)
        or set(result) != {"scope", "lesson", "boundary", "falsifier", "cases"}
        or result["scope"] not in TAGS
    ):
        raise ValueError("Invalid lesson candidate")
    if any(
        not isinstance(result[k], str) or not 1 <= len(result[k].strip()) <= 700
        for k in ("lesson", "boundary", "falsifier")
    ):
        raise ValueError("Incomplete lesson")
    refs = result["cases"]
    if (
        not isinstance(refs, list)
        or any(not isinstance(k, str) or k not in inputs["observations"] for k in refs)
        or len(refs) != len(set(refs))
    ):
        raise ValueError("Missing lesson evidence")
    if result["scope"] != "none" and not refs:
        raise ValueError("No supporting observations")
    return {k: result[k] for k in ("scope", "lesson", "boundary", "falsifier", "cases")}


def signal(seed, reports, decision):
    # A page reached twice does not become an independent witness.
    urls = sources(seed, reports)
    return {
        "pages": len({page(url) for url in urls.values()}),
        "origins": len({page(url)[0].removeprefix("www.") for url in urls.values()}),
        "repeated_page": len({page(url) for url in urls.values()}) < len(urls),
        "web_leads": len(urls) - 1,
        "cited": [r["source"] for r in decision["assessments"]] if decision else [],
    }
