"""The public cost control predates versioned simulations. Keep its recording intact."""

import json
from importlib.resources import files

from ..domain.challenges import fingerprint
from ..domain.cost_projection import CostDefinition


def published_cost_definition(expected_id):
    resource = files(__package__).joinpath("cost-study-v1.json")
    data = json.loads(resource.read_text(encoding="utf-8"))
    if fingerprint(data) != expected_id:
        raise ValueError("Changed published cost definition.")
    return CostDefinition.parse(data)
