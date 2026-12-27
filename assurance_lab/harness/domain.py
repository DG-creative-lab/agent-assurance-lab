"""Bounded, inspectable decisions. Search results are suggestions only."""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Policy:
    version: str = "local-v1"
    max_terms: int = 12
    max_sources: int = 3
    excerpt_chars: int = 220
    max_context_chars: int = 12000


@dataclass(frozen=True)
class Document:
    key: str
    name: str
    body: str
    kind: str
    created: str


@dataclass(frozen=True)
class Hit:
    key: str
    offset: int
    matched: tuple[str, ...]


STOP = frozenset(
    [
        "the",
        "and",
        "for",
        "with",
        "from",
        "what",
        "why",
        "when",
        "who",
        "does",
        "this",
        "are",
        "can",
        "how",
        "which",
        "would",
        "should",
        "could",
        "about",
        "that",
        "our",
        "you",
        "have",
        "want",
        "need",
        "find",
        "show",
        "using",
        "please",
        "will",
        "where",
    ]
)


def keywords(query, policy):
    terms = re.findall(r"[^\W_]+", query.lower())
    return tuple(dict.fromkeys(t for t in terms if 1 < len(t) <= 64 and t not in STOP))[
        : policy.max_terms
    ]


def discovery_terms(query, policy, related):
    """Retain all original terms before spending spare capacity on related words."""
    original = keywords(query, policy)
    additions = (alias for word in original for alias in related.get(word, ()))
    terms = tuple(dict.fromkeys((*original, *additions)))[: policy.max_terms]
    return original, terms


def route(query, requested, options, rules, policy):
    if (
        not isinstance(requested, str)
        or not options
        or requested != "auto"
        and requested not in options
    ):
        raise PermissionError("Method unavailable")
    if requested != "auto":
        choice, reason = requested, "Selected explicitly."
    else:
        choice = next(iter(options))
        reason = "No specific cue matched. Using the first enabled method."
        for method, pattern, explanation in rules:
            if method in options and re.search(pattern, query, re.IGNORECASE):
                choice, reason = method, explanation
                break
    return {
        "method": choice,
        "name": options[choice],
        "reason": reason,
        "policy": policy.version,
        "limit": policy.max_context_chars,
    }


def excerpt(doc, hit, limit):
    start = max(0, hit.offset - limit // 3)
    return {
        "id": doc.key,
        "kind": doc.kind,
        "name": doc.name,
        "created": doc.created,
        "matched": list(hit.matched),
        "start": start,
        "excerpt": doc.body[start : start + limit],
    }
