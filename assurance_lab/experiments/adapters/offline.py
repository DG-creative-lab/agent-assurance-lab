"""A deterministic recorded scenario and two separately versioned evaluation rules."""

from ..domain import Scenario, Verdict


def recorded_shortlist(scenario: Scenario) -> tuple[str, ...]:
    return scenario.shortlist


def anywhere(target: str, shortlist: tuple[str, ...]) -> Verdict:
    return Verdict.MATCH if target in shortlist else Verdict.MISS


def first_position(target: str, shortlist: tuple[str, ...]) -> Verdict:
    return Verdict.MATCH if shortlist[0] == target else Verdict.MISS


RULES = {"exact-mention/v1": anywhere, "first-position/v1": first_position}
