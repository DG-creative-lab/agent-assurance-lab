"""A fixed, unlabelled merchant panel and four interleaved rounds."""

from itertools import combinations

from .challenges import fingerprint

VERSION = "merchant-repeats/v1"
CORPUS = "a980dfc6b79e8f9ea6d90d652029d580f054b39cf61d0af91bdd5fc84d8305e7"
ROUNDS = 4
BUDGET = 64


def schedule(rows):
    if fingerprint(rows) != CORPUS or len(rows) * ROUNDS != BUDGET:
        raise ValueError("Expected the frozen merchant panel.")
    # Same spacing between reads of the same case in each round.
    return [
        ({"request": r * len(rows) + i, "round": r + 1, "id": row["id"]}, row)
        for r in range(ROUNDS)
        for i, row in enumerate(rows, 1)
    ]


def consistency(answers):
    """Failed attempts cannot contribute to agreement, even with each other."""
    valid = [a for a in answers if a is not None]
    verdicts = [a["verdict"] for a in valid]
    split = len(set(verdicts)) > 1
    return {
        "failed": ROUNDS - len(valid),
        "split": split,
        "stable": len(valid) == ROUNDS and not split,
        "same_reason": len(valid) == ROUNDS and len({a["reason"] for a in valid}) == 1,
        "same_quote": len(valid) == ROUNDS and len({a["quote"] for a in valid}) == 1,
        "matching_pairs": sum(a == b for a, b in combinations(verdicts, 2)),
        "assessed_pairs": len(valid) * (len(valid) - 1) // 2,
    }
