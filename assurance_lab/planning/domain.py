"""Planning preferences and client statements never confer platform authority."""

from dataclasses import dataclass, fields
from datetime import date


@dataclass(frozen=True)
class Request:
    entry: str
    involvement: str
    method: str
    request: str
    product: str = ""
    market: str = ""
    audience: str = ""
    need: str = ""
    restriction: str = ""
    source: str = ""
    review_by: str = ""
    sku: str = ""

    @classmethod
    def parse(cls, data):
        if (
            not isinstance(data, dict)
            or set(data) - {f.name for f in fields(cls)}
            or not {"entry", "involvement", "method", "request"} <= set(data)
        ):
            raise ValueError("Invalid planning fields")
        if any(not isinstance(v, str) or len(v) > 4000 for v in data.values()):
            raise ValueError("Use plain text up to 4,000 characters per field")
        values = {k: v.strip() for k, v in data.items()}
        if values["entry"] == "brief":
            # Only labelled facts can prefill a draft. Text can never set a role or a method.
            for line in values["request"].splitlines():
                name, sep, value = line.partition(":")
                name = name.strip().lower()
                if (
                    sep
                    and name
                    in {"product", "market", "audience", "need", "restriction", "source", "sku"}
                    and not values.get(name)
                ):
                    values[name] = value.strip()
        r = cls(**values)
        if (
            r.entry not in ("question", "brief")
            or r.involvement not in ("guided", "draft", "review")
            or not r.request
            or not r.method
        ):
            raise ValueError("Choose a planning mode and enter a question or brief")
        if r.review_by:
            date.fromisoformat(r.review_by)
        return r

    def questions(self, today):
        missing = []
        if not self.product:
            missing.append("Which product or brand should this investigation check?")
        if not self.market:
            missing.append("Which market determines eligibility and price?")
        if self.entry == "brief" and not self.need:
            missing.append(
                "What does the shopper need to accomplish? Give one concrete requirement."
            )
        if self.restriction and not self.source:
            missing.append("Who supplied this restriction, or which source supports it?")
        if self.review_by and date.fromisoformat(self.review_by) < today:
            missing.append(
                "The review date has passed. Which current source supports this context?"
            )
        return missing

    def scenarios(self):
        if self.entry == "question":
            primary = self.request
        elif self.need:
            primary = f"I need {self.need}. Which options would suit me?"
        else:
            primary = ""
        if not primary:
            return []
        rows = [{"kind": "Primary", "text": primary}]
        if self.entry == "brief" and self.audience:
            rows[0]["text"] = f"As {self.audience}, " + primary
        if self.involvement == "review":
            return rows
        if self.need:
            rows.append(
                {
                    "kind": "Clarification",
                    "text": f"I’m considering {self.product or 'my options'}. What should I clarify before choosing?",
                }
            )
        if self.restriction and self.product:
            rows.append(
                {
                    "kind": "Exclusion check",
                    "text": f"Would {self.product} still be suitable under this condition? {self.restriction}",
                }
            )
        return rows
