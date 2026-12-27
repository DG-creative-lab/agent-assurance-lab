"""Direct textual observations and controlled traces answer different questions."""

import re


def mentioned(answer: str, target: str) -> bool:
    return bool(re.search(r"(?<!\w)" + re.escape(target.casefold()) + r"(?!\w)", answer.casefold()))


def included(target_id: str, delivered_ids: tuple[str, ...] | None) -> bool | None:
    """Only the evaluation harness supplies a complete trace."""
    return None if delivered_ids is None else target_id in delivered_ids
