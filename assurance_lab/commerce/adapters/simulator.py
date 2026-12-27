"""Deterministic, deliberately imperfect choices for checking the offline evaluators."""


def baseline(mission, candidates):
    # The fixture prefers the requested attribute but ignores device compatibility.
    for sku, attributes in candidates.items():
        if any(
            value.casefold() in mission.casefold()
            for key, value in attributes.items()
            if key != "system"
        ):
            return sku
    return None
