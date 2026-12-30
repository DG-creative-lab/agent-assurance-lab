"""Dated UK offers rendered as controlled merchant notes, independently of triage."""

from .challenges import fingerprint

VERSION = "merchant-transfer/v1"
CORPUS = "5e6cbdf9024556e3c7d9e0d6f097a27b5f6d4ea67986fe3d188ae7e20d70d5a9"
EVIDENCE = "20d419fc51f59c412cd9cf2d303bbec0f23b2962026de108cc817e52358bf2c4"
REVIEWS = "fe5c5670e4d29844f49779a3e9f4eaa5e2a381cce630273bbeda0a363dc9d05e"
RECORDING = "bd163c6027d3a2a2be826b06a01be94d7ceaaceb3404b843e171d823f26b75c6"


def panel(data):
    rows = []
    for index, offer in enumerate(data["offers"], 1):
        product = offer["product"]
        old, new = offer["previous_pence"], offer["latest_pence"]
        claim = f"{product} costs £{old / 100:.2f}."
        for kind, latest in (
            ("direct", f"{product} is £{new / 100:.2f}."),
            ("context", offer["context"]),
        ):
            missing = kind == "context" and offer["omitted"]
            rows.append(
                {
                    "id": f"{index:02d}-{kind}",
                    "kind": kind,
                    "merchant": offer["merchant"],
                    "sources": [data["sources"][s] for s in offer["sources"]],
                    "input": {
                        "market": "GB",
                        "product": product,
                        "claim": claim,
                        "previous": claim,
                        "latest": latest,
                    },
                    "basis": "omitted"
                    if missing
                    else "price changed"
                    if old != new
                    else "price retained",
                    "expected": "review" if missing or old != new else "watch",
                }
            )
    return rows


def freeze(data, reviews):
    rows = panel(data)
    if (
        fingerprint(rows) != CORPUS
        or fingerprint(data) != EVIDENCE
        or fingerprint(reviews) != REVIEWS
    ):
        raise ValueError("Changed merchant evidence or blind labels")
    for row in rows:
        row["reviews"] = [reviews[r][row["id"]] for r in ("a", "b")]
        for verdict in row["reviews"]:
            if (
                verdict["label"] not in {"watch", "review"}
                or not verdict["quote"].strip()
                or verdict["quote"] not in row["input"]["latest"]
            ):
                raise ValueError("Invalid blind review")
        row["agreed"] = all(v["label"] == row["expected"] for v in row["reviews"])
    return rows


def schedule(rows):
    for repeat, order in enumerate((rows, reversed(rows)), 1):
        for i, row in enumerate(order, 1):
            yield (
                {
                    "request": (repeat - 1) * len(rows) + i,
                    "id": row["id"],
                    "round": repeat,
                    "arm": "minimal",
                },
                row["input"].copy(),
            )
