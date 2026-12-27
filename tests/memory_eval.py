"""Synthetic retrieval probe. No production traffic or training on project data."""

from pathlib import Path
from tempfile import TemporaryDirectory

from assurance_lab.commerce.domain.vocabulary import RELATED
from assurance_lab.contracts import Project
from assurance_lab.harness.adapters.sqlite import SQLiteIndex
from assurance_lab.harness.application import suggest
from assurance_lab.harness.domain import Document, Policy, keywords

SCOPE = Project("synthetic", "search")
DOCS = [
    Document(
        "pods",
        "catalogue.md",
        "House Decaf capsules for Original machines. C742.",
        "file",
        "2026-01-01",
    ),
    Document("filter", "filter.md", "Ground beans for pour over. C943.", "file", "2026-01-01"),
    Document(
        "returns",
        "delivery.md",
        "Free refunds within thirty days. Mainland only.",
        "file",
        "2026-01-01",
    ),
    Document("bike", "service.md", "Bicycle battery replacement R812.", "file", "2026-01-01"),
]
# None requires abstention. The labels are visible only to the evaluator.
CASES = [
    ("Which capsules fit Original machines?", "pods"),
    ("C943", "filter"),
    ("Battery R812", "bike"),
    ("Delivery refunds", "returns"),
    ("Filter", "filter"),
    ("Can I return my order?", "returns"),
    ("Decaffeinated pods", "pods"),
    ("Ski hire", None),
    ("Is overnight delivery guaranteed?", None),
    ("How do I recycle capsules?", None),
]


def evaluate():
    with TemporaryDirectory() as root:
        index = SQLiteIndex(SCOPE, Path(root))
        policy = Policy()
        for query, expected in CASES:
            name_hits = [
                doc.key
                for doc in DOCS
                if set(keywords(doc.name, policy)) & set(keywords(query, policy))
            ]
            hits = suggest(SCOPE, index, DOCS, query, policy)
            expanded = suggest(SCOPE, index, DOCS, query, policy, related=RELATED)
            yield query, expected, name_hits, [h["id"] for h in hits], [h["id"] for h in expanded]


if __name__ == "__main__":
    rows = list(evaluate())
    for query, expected, baseline, actual, expanded in rows:
        print(
            query,
            "· target",
            expected,
            "· filename",
            baseline,
            "· FTS",
            actual,
            "· expanded",
            expanded,
        )
    for index, name in [(2, "Filename"), (3, "Passage search"), (4, "Expanded search")]:
        known = [r for r in rows if r[1]]
        unknown = [r for r in rows if not r[1]]
        print(
            name,
            "· top 1",
            sum(r[index][:1] == [r[1]] for r in known),
            "/",
            len(known),
            "· top 3",
            sum(r[1] in r[index][:3] for r in known),
            "/",
            len(known),
            "· empty on unsupported",
            sum(not r[index] for r in unknown),
            "/",
            len(unknown),
        )
