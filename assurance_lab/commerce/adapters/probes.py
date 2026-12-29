"""Direct, bounded requests. Never persist provider envelopes, keys or continuation tokens."""

import json
from dataclasses import replace
from http.client import HTTPException, HTTPSConnection

from ..ports import CollectionError, NoAnswer
from . import serpapi
from .imports import _responses, _serp, _text


def _openai(plan, key, before, usage):
    body = {
        "model": plan["model"],
        "input": plan["question"],
        "store": False,
        "reasoning": {"effort": "low"},
        "tools": [
            {
                "type": "web_search",
                "user_location": {"type": "approximate", "country": plan["market"]},
            }
        ],
        "tool_choice": "required",
        "max_tool_calls": plan["max_tool_calls"],
        "max_output_tokens": plan["max_output_tokens"],
    }
    client = HTTPSConnection("api.openai.com", timeout=60)
    try:
        before()
        client.request(
            "POST",
            "/v1/responses",
            json.dumps(body),
            {"Content-Type": "application/json", "Authorization": "Bearer " + key},
        )
        response = client.getresponse()
        if response.status == 404:
            raise CollectionError("missing_endpoint")
        if response.status != 200:
            raise CollectionError(_failure(response.status))
        raw = response.read(512001)
        if len(raw) > 512000 or key.encode() in raw:
            raise CollectionError("failed")
        data = json.loads(raw)
    finally:
        client.close()
    if (
        "environment" in data
        or data.get("format") == "synthetic-answer/v1"
        or data.get("object") != "response"
    ):
        raise CollectionError("failed")
    usage["provider_ids"].append(_text(data["id"], "response ID", 200))
    for field in ("input_tokens", "output_tokens"):
        value = (data.get("usage") or {}).get(field)
        if type(value) is int and value >= 0:
            usage[field] = value
    searches = [t for t in data["output"] if t.get("type") == "web_search_call"]
    usage["web_search_calls"] = len(searches)
    usage["completed_search_events"] = sum(t.get("status") == "completed" for t in searches)
    usage["unresolved_search_events"] = sum(
        t.get("status") in ("searching", "in_progress") for t in searches
    )
    if data["status"] != "completed":
        raise CollectionError("incomplete")
    capture = _responses(data, plan)
    links = []
    offset = 0
    for message in data["output"]:
        if message.get("type") != "message" or message.get("role") != "assistant":
            continue
        for part in message["content"]:
            if part["type"] != "output_text":
                continue
            raw_text = part["text"]
            shift = offset - (len(raw_text) - len(raw_text.lstrip()))
            for a in part.get("annotations", []):
                if a.get("type") != "url_citation":
                    continue
                start, end = a.get("start_index"), a.get("end_index")
                if (
                    type(start) is int
                    and type(end) is int
                    and 0 <= start < end <= len(raw_text)
                    and a["url"] in capture.citations
                ):
                    links.append({"start": shift + start, "end": shift + end, "url": a["url"]})
            offset += len(raw_text.strip()) + 1
    return replace(
        capture, source="OpenAI Responses · active probe", context=plan["conditions"]
    ), links


def _failure(status):
    if status in (401, 403):
        return "denied"
    return "limited" if status in (402, 429) else "failed"


def _google(plan, key, before, usage):
    mode = plan["channel"] == "ai_mode"
    params = {
        "engine": "google_ai_mode" if mode else "google",
        "q": plan["question"],
        "gl": plan["market"].lower(),
        "hl": plan["language"],
        "device": plan["device"],
        "no_cache": "true",
    }

    def search(settings):
        before()
        try:
            result = serpapi._get(settings, key)
        except serpapi.SearchError as exc:
            raise CollectionError(_failure(exc.status)) from None
        if (
            "environment" in result
            or result.get("format") == "synthetic-answer/v1"
            or result["search_metadata"]["status"] != "Success"
        ):
            raise CollectionError("failed")
        search_id = _text(result["search_metadata"]["id"], "search ID", 200)
        if "page_token" in settings and settings["page_token"] in search_id:
            raise CollectionError("failed")
        usage["provider_ids"].append(search_id)
        # The detail request changes engine but inherits the original question and locale.
        serpapi.validate_echo(result, {**params, **settings})
        return result

    if plan.get("free_only"):
        usage["account_checks"] = 1
        try:
            allowed = serpapi.free_capacity(key, plan["max_requests"])
        except (OSError, HTTPException, ValueError, RecursionError):
            allowed = False
        if not allowed:
            raise CollectionError("free_quota")
    result = search(params)
    token = None
    section = result if mode else result.get("ai_overview") or {}
    if not mode and not section.get("text_blocks") and section.get("page_token"):
        token = _text(section["page_token"], "overview token", 8192)
        result = search({"engine": "google_ai_overview", "page_token": token, "no_cache": "true"})
        section = result.get("ai_overview") or {}
    if not section.get("text_blocks"):
        raise NoAnswer
    # Both Google engines expose text_blocks and references. Preserve separate surface labels.
    data = {
        "search_metadata": result["search_metadata"],
        "search_parameters": params,
        "ai_overview": section,
    }
    capture = _serp(data, plan)
    if token and (token in repr(capture) or token in repr(usage)):
        usage["provider_ids"] = []
        raise CollectionError("failed")
    return replace(capture, source="SerpApi · active probe"), []


def probe_reader(key):
    def read(plan, before, usage):
        try:
            fetch = _openai if plan["provider"] == "openai" else _google
            capture, links = fetch(plan, key, before, usage)
            if key in repr(capture) or key in repr(usage):
                raise CollectionError("failed")
            return capture, links
        except PermissionError:
            raise
        except TimeoutError:
            raise CollectionError("timed_out") from None
        except (
            OSError,
            HTTPException,
            ValueError,
            KeyError,
            TypeError,
            IndexError,
            AttributeError,
            OverflowError,
            RecursionError,
        ):
            raise CollectionError("failed") from None
        finally:
            if key in repr(usage):
                usage["provider_ids"] = []

    return read
