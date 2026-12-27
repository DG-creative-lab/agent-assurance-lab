"""Strict interchange for previously sanitised synthetic answers."""

import json
from datetime import datetime
from textwrap import indent

from ..domain import FORMAT, AnswerReview, RecordedAnswer


def _unique_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate field in recording")
    return result


def parse_recording(text: str) -> RecordedAnswer:
    data = json.loads(text, object_pairs_hook=_unique_fields)
    fields = {"format", "source_id", "revision", "captured_at", "prompt", "answer", "shortlist"}
    if (
        not isinstance(data, dict)
        or data.keys() != fields
        or data["format"] != FORMAT
        or not isinstance(data["shortlist"], list)
        or not isinstance(data["captured_at"], str)
    ):
        raise ValueError("Unsupported recording format")
    return RecordedAnswer(
        data["source_id"],
        data["revision"],
        datetime.fromisoformat(data["captured_at"]),
        data["prompt"],
        data["answer"],
        tuple(data["shortlist"]),
    )


def render_review(review: AnswerReview) -> str:
    item = review.observation
    source = item.source
    entries = [f"  {i}. {name.replace(chr(10), ' ')}" for i, name in enumerate(source.shortlist, 1)]
    return "\n".join(
        [
            f"{item.project.tenant_id} / {item.project.project_id} · {item.plugin_id} {item.plugin_version}",
            f"Synthetic answer · {source.source_id} · revision {source.revision}",
            f"Captured {source.captured_at.isoformat()} · imported by {item.imported_by}",
            "",
            "Recorded prompt",
            indent(source.prompt, "  "),
            "",
            "Recorded answer",
            indent(source.answer, "  "),
            "",
            "Visible shortlist",
            *(entries or ["  No entries annotated."]),
            "",
            "Limits of this observation",
            *(f"  • {gap.value}" for gap in review.missing),
            "  • This synthetic answer supports no claim about a live recommendation or sale.",
        ]
    )
