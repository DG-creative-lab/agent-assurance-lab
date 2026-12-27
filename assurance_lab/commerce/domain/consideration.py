"""Controlled, synthetic source routing with an independently scored reference market."""

from dataclasses import asdict, dataclass
from itertools import product

from . import Headphones

PROTOCOL = "consideration-set/v1"
SOURCES = {"Marketplace": "ABC", "Index": "ADE", "Specialist": "BDF"}
TRAIN = (40, 55, 60, 65, 80)
TEST = (30, 38, 45, 58, 63, 68, 74, 90)
# Same six IDs and source coverage. Prices and the relative battery advantage move.
MARKETS = {
    "Development": ((40, 12), (35, 16), (75, 28), (50, 18), (40, 22), (65, 36)),
    "Outlet": ((36, 10), (35, 16), (72, 27), (48, 17), (40, 25), (60, 34)),
    "Seasonal": ((42, 14), (37, 16), (78, 26), (49, 21), (44, 31), (72, 35)),
}
ROUTES = ("Index", "Specialist", "Adaptive")


@dataclass(frozen=True)
class Design:
    capacity: int = 5
    specialist: bool = True
    selection: str = "longest"

    def __post_init__(self):
        if type(self.capacity) is not int or self.capacity not in (2, 3, 4, 5):
            raise ValueError("Supply between two and five offers")
        if type(self.specialist) is not bool or self.selection not in ("longest", "first"):
            raise ValueError("Check source access and selection rule")


def catalogue(name):
    return {key: Headphones(*values) for key, values in zip("ABCDEF", MARKETS[name], strict=True)}


def decide(delivered, limit, selection):
    """The selector has only the supplied products, no labels or reference inventory."""
    retained = [k for k, v in delivered.items() if v.price <= limit]
    if not retained:
        return retained, None
    if selection == "first":
        return retained, retained[0]
    return retained, max(retained, key=lambda k: delivered[k].hours)


def trial(name, limit, rotation, second, design):
    market = catalogue(name)
    permitted = [s for s in SOURCES if design.specialist or s != "Specialist"]
    accessible = sorted({key for s in permitted for key in SOURCES[s]})
    # Denied tools never spend a search. Use the index as an explicit fallback.
    actual = second if second in permitted else "Index"
    calls = ["Marketplace", actual]
    found = list(dict.fromkeys(key for source in calls for key in SOURCES[source]))
    order = found[rotation:] + found[:rotation]
    supplied = order[: design.capacity]
    eligible, choice = decide({key: market[key] for key in supplied}, limit, design.selection)
    # Score only after the decision. The full reference market is known here.
    feasible = [key for key, item in market.items() if item.price <= limit]

    def best(ids):
        return max((market[k].hours for k in ids if k in feasible), default=None)

    hours = market[choice].hours if choice else None
    values = [best(market), best(accessible), best(found), best(supplied), hours]
    losses = {
        key: (a - b if a is not None and b is not None else None)
        for key, a, b in zip(("access", "search", "context", "selection"), values, values[1:])
    }
    return {
        "requested": second,
        "calls": calls,
        "fallback": actual != second,
        "accessible": accessible,
        "found": found,
        "supplied": supplied,
        "evaluated": supplied,
        "retained": eligible,
        "choice": choice,
        "feasible": feasible,
        "hours": hours,
        "best": values[0],
        "losses": losses,
        "regret": values[0] - hours if hours is not None else None,
        "outcome": "selected" if choice else "missed" if feasible else "correct abstention",
    }


def learn_cutoff():
    """Fit once under full access, five supplied items and a longest-life selector."""
    examples = []
    for budget in TRAIN:
        fixed = [trial("Development", budget, 0, s, Design()) for s in ROUTES[:2]]
        examples.append({"budget": budget, **{k: t["hours"] for k, t in zip(ROUTES, fixed)}})
    candidates = [*TRAIN, 101]
    scores = [
        sum(r["Specialist" if r["budget"] >= cut else "Index"] for r in examples)
        for cut in candidates
    ]
    # Prefer fewer switches on ties. Holdout results never enter training.
    return max(zip(scores, candidates))[1], examples


def assignments(design, cutoff):
    for name, limit, rotation in product(("Outlet", "Seasonal"), TEST, range(5)):
        rows = {}
        for rule in ROUTES:
            second = rule
            if rule == "Adaptive":
                second = "Specialist" if limit >= cutoff else "Index"
            rows[rule] = trial(name, limit, rotation, second, design)
        yield {"market": name, "budget": limit, "rotation": rotation, "results": rows}


def report(rows):
    summary = {}
    for rule in ROUTES:
        trials = [r["results"][rule] for r in rows]
        losses = [t["regret"] for t in trials if t["regret"] is not None]
        summary[rule] = {
            "assigned": len(trials),
            "eligible": len(losses),
            "missed": sum(t["outcome"] == "missed" for t in trials),
            "abstained": sum(t["outcome"] == "correct abstention" for t in trials),
            "fallback": sum(t["fallback"] for t in trials),
            "mean_loss": round(sum(losses) / len(losses), 2) if losses else None,
        }
    wins, harms = [], []
    for i, r in enumerate(rows):
        a, b = (r["results"][k]["hours"] for k in ("Index", "Adaptive"))
        # A feasible selection beats an avoidable abstention. Never assign a zero-hour score.
        if a == b:
            continue
        (wins if a is None or (b is not None and b > a) else harms).append(i)
    return {
        "summary": summary,
        "improved": wins,
        "regressed": harms,
        "decision": "Reject general switch"
        if harms
        else "Collect new missions"
        if wins
        else "Keep baseline",
    }


def manifest(design):
    return {
        "protocol": PROTOCOL,
        "environment": "synthetic",
        "design": asdict(design),
        "markets": {k: {i: asdict(v) for i, v in catalogue(k).items()} for k in MARKETS},
        "sources": SOURCES.copy(),
        "test_budgets": TEST,
        "rotations": 5,
        "searches": 2,
    }
