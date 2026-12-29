"""One explicit Google query and at most one follow-up. No automatic retries."""

import argparse
import json
from getpass import getpass
from http.client import HTTPSConnection
from urllib.parse import urlencode


class SearchError(ValueError):
    def __init__(self, status):
        super().__init__(f"SerpApi returned HTTP {status}")
        self.status = status


def free_capacity(key, required):
    """Read the free monthly balance only. Never expose the account response or extra credits."""
    connection = HTTPSConnection("serpapi.com", timeout=10)
    try:
        connection.request("GET", "/account.json?" + urlencode({"api_key": key}))
        response = connection.getresponse()
        if response.status != 200:
            return False
        account = json.loads(response.read(65536))
        return (
            isinstance(account, dict)
            and account.get("plan_id") == "free"
            and account.get("account_status") == "Active"
            and type(account.get("plan_searches_left")) is int
            and account["plan_searches_left"] >= required
        )
    finally:
        connection.close()


def _get(parameters, key):
    connection = HTTPSConnection("serpapi.com", timeout=30)
    try:
        connection.request(
            "GET", "/search?" + urlencode({**parameters, "api_key": key, "output": "json"})
        )
        response = connection.getresponse()
        if response.status != 200:
            raise SearchError(response.status)
        raw = response.read(8_000_001)
        if len(raw) > 8_000_000:
            raise ValueError("Search result too large")
        result = json.loads(raw)
        if result.get("search_metadata", {}).get("status") != "Success":
            raise ValueError("SerpApi did not return a completed search")
        return result
    finally:
        connection.close()


def validate_echo(result, expected):
    """A detail response may omit search settings but must not contradict them."""
    echoed = result.get("search_parameters", {})
    if not isinstance(echoed, dict) or any(
        echoed[field] != expected[field]
        for field in ("engine", "q", "gl", "hl", "device", "page_token")
        if field in expected and field in echoed
    ):
        raise ValueError("SerpApi returned conflicting search settings")


def fetch(query, country, language, device, key):
    parameters = {"engine": "google", "q": query, "gl": country, "hl": language, "device": device}
    result = _get(parameters, key)
    validate_echo(result, parameters)
    section = result.get("ai_overview") or {}
    parent = result["search_metadata"]["id"]
    if not section.get("text_blocks") and section.get("page_token"):
        followup = {"engine": "google_ai_overview", "page_token": section["page_token"]}
        result = _get(followup, key)
        validate_echo(result, {**parameters, **followup})
        section = result.get("ai_overview") or {}
        parameters["engine"] = "google_ai_overview"
    if not section.get("text_blocks"):
        raise ValueError("No Google AI Overview text captured. This is not a negative finding.")
    meta = result["search_metadata"]
    return {
        "search_metadata": {k: meta[k] for k in ("id", "created_at", "status")},
        "search_parameters": parameters,
        "parent_search_id": parent,
        "ai_overview": {k: section[k] for k in ("text_blocks", "references") if k in section},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query")
    parser.add_argument("--country", required=True)
    parser.add_argument("--language", required=True)
    parser.add_argument("--device", choices=("desktop", "mobile"), default="desktop")
    parser.add_argument(
        "--allow-billable-search",
        action="store_true",
        help="Permit this query to use up to two SerpApi requests",
    )
    args = parser.parse_args()
    if not args.allow_billable_search:
        parser.error("Set --allow-billable-search to permit up to two SerpApi requests")
    key = getpass("SerpApi key: ").strip()
    if not key:
        parser.error("Missing key")
    try:
        print(json.dumps(fetch(args.query, args.country, args.language, args.device, key)))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        parser.error("No usable overview returned. Check provider history before another request.")


if __name__ == "__main__":
    main()
