"""Immutable terms for offline comparisons. These estimates never authorise spending."""

from dataclasses import dataclass, replace
from statistics import median

from .acquisition_cost import METHODS, SCENARIOS


def _amount(value, minimum=0):
    if type(value) is not int or value < minimum:
        raise ValueError("Expected a non-negative integer amount or a positive timeout.")


@dataclass(frozen=True)
class Rates:
    input: int
    output: int
    search: int

    def __post_init__(self):
        for value in (self.input, self.output, self.search):
            _amount(value)

    def model_price(self, call):
        return call["input_tokens"] * self.input + call["output_tokens"] * self.output

    def web_quote(self, calls):
        readings = [c for c in calls if c["kind"] == "web"]
        return {
            "micro_usd": median(self.model_price(c) + self.search for c in readings),
            "ms": median(c["ms"] for c in readings),
        }


@dataclass(frozen=True)
class SavedQuote:
    micro_usd: int
    ms: int

    def __post_init__(self):
        _amount(self.micro_usd)
        _amount(self.ms)


@dataclass(frozen=True)
class Simulation:
    version: str
    methods: tuple[str, ...]
    scenarios: tuple[str, ...]
    timeout_ms: int
    timeout_charge: str
    timing: str
    overhead_ms_per_request: int
    search_quote: str
    saved: SavedQuote
    units: str
    rate_source: str
    rates: Rates

    def __post_init__(self):
        _amount(self.timeout_ms, 1)
        _amount(self.overhead_ms_per_request)
        if (
            self.version != "acquisition/v1"
            or self.timing != "serial-plus-lookup/nearest-rank-p95/v1"
            or self.search_quote != "median-authority-web-calls/v1"
            or self.timeout_charge != "full-reservation"
            or self.units != "micro-USD per input token, output token and search"
            or not isinstance(self.rate_source, str)
            or not self.rate_source.strip()
        ):
            raise ValueError("Unsupported cost simulation terms.")
        for selected, supported in ((self.methods, METHODS), (self.scenarios, SCENARIOS)):
            if (
                not selected
                or len(set(selected)) != len(selected)
                or set(selected) - set(supported)
            ):
                raise ValueError("Invalid cost simulation strategies.")

    def project(self, *, timeout_ms=None, rates=None, overhead_ms_per_request=None):
        changes = {}
        if timeout_ms is not None:
            changes["timeout_ms"] = timeout_ms
        if overhead_ms_per_request is not None:
            changes["overhead_ms_per_request"] = overhead_ms_per_request
        if rates is not None:
            if not isinstance(rates, (list, tuple)) or len(rates) != 3:
                raise ValueError("Provide input, output and search rates.")
            changes.update(rates=Rates(*rates), rate_source="Hypothetical offline rates")
        return replace(self, **changes)

    def elapsed(self, calls, status, quote):
        elapsed = sum(call["ms"] + self.overhead_ms_per_request for call in calls)
        if status == "timeout":
            elapsed += self.timeout_ms
        elif status == "opened":
            elapsed += quote["ms"]
        return elapsed


@dataclass(frozen=True)
class CostDefinition:
    protocol: str
    recording: str
    ordered_requests: str
    result: str
    limit: int
    evaluator: str
    simulation: Simulation

    @classmethod
    def parse(cls, data):
        terms = data["simulation"]
        simulation = Simulation(
            **{
                **terms,
                "methods": tuple(terms["methods"]),
                "scenarios": tuple(terms["scenarios"]),
                "rates": Rates(**terms["rates"]),
                "saved": SavedQuote(**terms["saved"]),
            }
        )
        return cls(**{**data, "simulation": simulation})
