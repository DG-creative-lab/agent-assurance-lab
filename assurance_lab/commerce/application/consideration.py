"""Pure paired experiment. No credentials, external effects or client data."""

import json

from ..domain.consideration import PROTOCOL, Design, assignments, learn_cutoff, manifest, report


def consideration_study(fields):
    if not isinstance(fields, dict) or set(fields) != set(Design.__dataclass_fields__):
        raise ValueError("Expected source access, context capacity and selection rule")
    design = Design(**fields)
    cutoff, examples = learn_cutoff()
    rows = list(assignments(design, cutoff))
    return {
        **manifest(design),
        "cutoff": cutoff,
        "training": examples,
        "trials": rows,
        **report(rows),
    }


def replay_study(record):
    """Recompute all inputs and outputs. Equality does not establish who produced the file."""
    if not isinstance(record, dict) or record.get("protocol") != PROTOCOL:
        raise ValueError("Unsupported study protocol")
    actual = consideration_study(record.get("design"))
    if json.dumps(record, sort_keys=True, allow_nan=False) != json.dumps(
        actual, sort_keys=True, allow_nan=False
    ):
        raise ValueError("The exported protocol or results do not match this replay")
    return actual
