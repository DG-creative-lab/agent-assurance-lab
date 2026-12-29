"""Extract a limited projection from supplied exports. Never infer verified provenance."""

from datetime import UTC, datetime

from ..domain import Capture, Comparison, public_link

PUBLIC_ARTICLE = "https://www.which.co.uk/news/article/can-you-get-a-good-deal-in-the-sales-using-ai-aJecz4r1AkR4"
MANUAL = {
    "ChatGPT",
    "OpenAI Dots",
    "Meta Muse",
    "Google AI Overview",
    "Google AI Mode",
    "Grok",
    "Perplexity",
    "Other",
}


def published_case():
    return (
        Capture(
            "ChatGPT",
            "Published test · Which?",
            "2026-10-18",
            "UK",
            "Find the lowest price for a 12-inch Microsoft Surface Pro.",
            "Which? reports that ChatGPT identified a £919.08 offer from the Microsoft Store for a 12-inch Surface Pro.",
            (PUBLIC_ARTICLE,),
        ),
        Comparison(
            "Surface Pro",
            "12-inch",
            "12-inch",
            quoted="919.08",
            landed="999.00",
            seller="Microsoft Store",
        ),
    )


def _text(value, label, limit=50000):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"Invalid or missing {label}")
    return value.strip()


def _links(urls):
    return tuple(dict.fromkeys(public_link(_text(url, "citation", 4096)) for url in urls))


def _blocks(items):
    for block in items:
        for key in ("title", "snippet"):
            if block.get(key):
                yield _text(block[key], "text block")
        for key in ("list", "text_blocks"):
            if block.get(key):
                yield from _blocks(block[key])


def _serp(data, fields):
    meta = data["search_metadata"]
    params = data["search_parameters"]
    if meta["status"] != "Success" or params["engine"] not in {
        "google",
        "google_ai_overview",
        "google_ai_mode",
    }:
        raise ValueError("Use a successful Google Search or AI Overview result from SerpApi")
    mode = params["engine"] == "google_ai_mode"
    section = data if mode and "text_blocks" in data else data.get("ai_overview") or {}
    if not section.get("text_blocks"):
        raise ValueError(
            "No overview text captured. A page token or an ordinary SERP is insufficient."
        )
    created = datetime.strptime(meta["created_at"], "%Y-%m-%d %H:%M:%S UTC").replace(tzinfo=UTC)
    return Capture(
        "Google AI Mode" if mode else "Google AI Overview",
        "SerpApi export",
        created.date().isoformat(),
        fields["market"],
        _text(params.get("q") or fields.get("question"), "original query"),
        "\n".join(_blocks(section["text_blocks"])),
        _links(r["link"] for r in section.get("references", []) if r.get("link")),
        source_time=created.isoformat(),
        reference=_text(meta["id"], "search ID", 200),
        context=" · ".join(
            _text(params[k], k, 160) for k in ("gl", "hl", "device", "location") if params.get(k)
        ),
    )


def _profound(data):
    rows = data["data"]
    if not isinstance(rows, list) or len(rows) != 1:
        raise ValueError("Choose a Profound v2 answer export containing exactly one run")
    row = rows[0]
    if not isinstance(row.get("citations", []), list) or "environment" in row:
        raise ValueError("Expected a Profound answer with a list of citation URLs")
    return Capture(
        _text(row["model"]["name"], "platform name", 200),
        "Profound export",
        _text(row["date"], "run date", 10),
        _text(row["region"], "region", 200),
        _text(row["prompt"], "prompt"),
        _text(row["response"], "answer"),
        _links(row.get("citations", [])),
        reference=_text(row["run_id"], "run ID", 200),
    )


def _responses(data, fields):
    if data["object"] != "response" or data["status"] != "completed":
        raise ValueError("Use a completed OpenAI Responses API export")
    parts = [
        part
        for message in data["output"]
        if message.get("type") == "message" and message.get("role") == "assistant"
        for part in message["content"]
        if part["type"] == "output_text"
    ]
    created = datetime.fromtimestamp(data["created_at"], UTC)
    return Capture(
        "OpenAI Responses API",
        "Model API export",
        created.date().isoformat(),
        fields["market"],
        _text(fields["question"], "original prompt"),
        "\n".join(_text(part["text"], "answer") for part in parts),
        _links(
            a["url"] for p in parts for a in p.get("annotations", []) if a["type"] == "url_citation"
        ),
        _text(data["model"], "model", 200),
        _text(data["id"], "response ID", 200),
        source_time=created.isoformat(),
    )


def read_case(payload):
    if not isinstance(payload, dict) or set(payload) - {"kind", "data", "capture", "comparison"}:
        raise ValueError("Unexpected source or authority fields")
    fields = payload["capture"]
    details = payload["comparison"]
    if (
        not isinstance(fields, dict)
        or not isinstance(details, dict)
        or set(details) - set(Comparison.__dataclass_fields__)
        or set(fields) - {"surface", "market", "captured", "question", "answer", "link"}
        or any(not isinstance(v, str) for v in (*fields.values(), *details.values()))
    ):
        raise ValueError("Unexpected investigation fields")
    kind = payload["kind"]
    if isinstance(payload.get("data"), dict) and (
        "environment" in payload["data"] or payload["data"].get("format") == "synthetic-answer/v1"
    ):
        raise ValueError("Synthetic traces belong in the evaluation lab")
    if kind == "manual" and fields["surface"] in MANUAL and payload.get("data") is None:
        capture = Capture(
            fields["surface"],
            "Manual capture",
            fields["captured"],
            fields["market"],
            fields["question"],
            fields["answer"],
            _links([fields["link"]]) if fields.get("link") else (),
        )
    elif kind == "serpapi":
        capture = _serp(payload["data"], fields)
    elif kind == "profound":
        capture = _profound(payload["data"])
    elif kind == "responses":
        capture = _responses(payload["data"], fields)
    else:
        raise ValueError("Unsupported source. Simulations belong in the evaluation lab.")
    return capture, Comparison(**{k: v.strip() for k, v in details.items()})
