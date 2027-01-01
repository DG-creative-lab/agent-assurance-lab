"""One bounded model call with a fresh context, or a local literal baseline."""

import json

from ..domain.validator import REASONS, judge, literal
from ..ports import Assessed, EvidenceReader, FailedRead, Passage, ReadPassage

TOOL = "read-passage/v1"
SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["reason", "quote"],
    "properties": {
        "reason": {"type": "string", "enum": list(REASONS)},
        "quote": {"type": "string"},
    },
}


def literal_reader(case: Passage) -> Assessed:
    return {"status": "assessed", "assessment": literal(case)}


def _failed() -> FailedRead:
    return {
        "status": "failed",
        "reason": "No valid grounded assessment. Review manually and check usage before any retry.",
    }


def _isolated(call, *args):
    # JSON preserves presentation order. A sorted digest would miss reordered fields.
    snapshot = json.dumps(args, allow_nan=False)
    sent = json.loads(snapshot)
    answer = json.loads(json.dumps(call(*sent), allow_nan=False))
    if json.dumps(sent, allow_nan=False) != snapshot:
        raise ValueError("Reader changed its request.")
    return answer


def model_reader(reader: EvidenceReader, instructions: str) -> ReadPassage:
    """Bind the reviewed procedure once. Callers can supply only evidence."""

    def read(case: Passage) -> Assessed | FailedRead:
        # Explicit projection keeps the answer, selected human quote, URLs and labels out.
        try:
            evidence = {k: case[k] for k in ("product", "market", "captured", "claim", "passage")}
            output = _isolated(reader.complete, instructions, evidence, SCHEMA, 600)
            assessment = judge(evidence, output)
        except (ValueError, TypeError, KeyError, IndexError, OSError, RecursionError):
            return _failed()
        return {"status": "assessed", "assessment": assessment}

    return read


def checked_read(read: ReadPassage, case: Passage) -> Assessed | FailedRead:
    """A replacement passage reader cannot supply step metadata or revise prior steps."""
    try:
        result = _isolated(read, case)
        if result["status"] != "assessed":
            return _failed()
        assessment = result["assessment"]
        if assessment["reason"] == "not_identical":
            expected = literal(case)
        else:
            expected = judge(case, {k: assessment[k] for k in ("reason", "quote")})
        if result != {"status": "assessed", "assessment": expected}:
            return _failed()
        return result
    except (ValueError, TypeError, KeyError, IndexError, OSError, RecursionError):
        return _failed()
