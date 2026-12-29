"""One bounded model call with a fresh context, or a local literal baseline."""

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


def model_reader(reader: EvidenceReader, instructions: str) -> ReadPassage:
    """Bind the reviewed procedure once. Callers can supply only evidence."""

    def read(case: Passage) -> Assessed | FailedRead:
        # Explicit projection keeps the answer, selected human quote, URLs and labels out.
        evidence = {k: case[k] for k in ("product", "market", "captured", "claim", "passage")}
        try:
            output = reader.complete(instructions, evidence, SCHEMA, 600)
            assessment = judge(evidence, output)
        except (ValueError, TypeError, KeyError, IndexError, OSError, RecursionError):
            return {
                "status": "failed",
                "reason": "No valid grounded assessment. Review manually and check usage before any retry.",
            }
        return {"status": "assessed", "assessment": assessment}

    return read
