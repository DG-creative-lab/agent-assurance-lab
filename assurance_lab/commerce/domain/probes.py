"""One explicit research assignment, independent of the chat model and its context."""

import re

from . import market_code

CHANNELS = {
    "responses": ("OpenAI Responses API", "openai", 1),
    "overview": ("Google AI Overview", "serpapi", 2),
    "ai_mode": ("Google AI Mode", "serpapi", 1),
}
MODEL = "gpt-5-mini"


def plan_probe(fields):
    if not isinstance(fields, dict) or set(fields) != {"channel", "question", "market", "target"}:
        raise ValueError("Supply a surface, question, market and local target.")
    if any(not isinstance(v, str) or not v.strip() or not v.isprintable() for v in fields.values()):
        raise ValueError("Use a single line of public text for each field.")
    channel = fields["channel"]
    if channel not in CHANNELS:
        raise ValueError("Choose a supported research surface.")
    question = fields["question"].strip()
    target = fields["target"].strip()
    country = market_code(fields["market"]).upper()
    if len(question) > 600 or len(target) > 120 or not re.fullmatch("[A-Z]{2}", country):
        raise ValueError("Use up to 600 characters, a short target and a two-letter country.")
    if re.search(
        r"(?i)\b(?:sk-|bearer\s+|api[_-]?key=)\S{10,}|\b[a-f0-9]{64}\b|[\w.+-]+@[\w.-]+\.\w+",
        question + " " + target,
    ):
        raise ValueError("Remove private information and credentials from the question.")
    surface, provider, limit = CHANNELS[channel]
    plan = {
        "action": "read",
        "policy": "research/v1",
        "channel": channel,
        "surface": surface,
        "provider": provider,
        "question": question,
        "target": target,
        "market": country,
        "max_requests": limit,
        "origin": "research_probe",
        "target_in_prompt": target.casefold() in question.casefold(),
    }
    if provider == "openai":
        return {
            **plan,
            "model": MODEL,
            "max_output_tokens": 1800,
            "max_tool_calls": 1,
            "conditions": "Fresh API response · approximate country · required web search",
            "cost": "One Responses request with up to one web search and 1,800 output tokens. Input and search content may also incur charges.",
        }
    return {
        **plan,
        "language": "en",
        "device": "desktop",
        "conditions": "English · desktop · country targeting · bypass SerpApi cache",
        "cost": "Up to two SerpApi searches if Google requires a separate overview request."
        if limit == 2
        else "One SerpApi search.",
    }
