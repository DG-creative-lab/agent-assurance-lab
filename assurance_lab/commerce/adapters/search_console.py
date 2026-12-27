"""Opt-in, single, read-only Google Search Console request. Never load ambient credentials."""

import argparse
import json
import math
from datetime import date
from getpass import getpass
from http.client import HTTPSConnection
from urllib.parse import quote

from ..domain import public_link


def performance(data):
    """Normalise only our own request/response envelope. An export alone lacks scope."""
    request = data["request"]
    if (
        request["scope"] != "generativeAi"
        or request["type"] != "web"
        or request["dimensions"] != ["page"]
        or date.fromisoformat(request["startDate"]) > date.fromisoformat(request["endDate"])
    ):
        raise ValueError("Expected Search Console generative AI page data")
    site = data["site"]
    if not isinstance(site, str) or not site.startswith(("https://", "sc-domain:")):
        raise ValueError("Expected a Search Console property")
    rows = []
    for row in data["response"].get("rows", []):
        (page,) = row["keys"]
        clicks, impressions = row["clicks"], row["impressions"]
        if any(
            type(v) not in (int, float) or not math.isfinite(v) or v < 0 or int(v) != v
            for v in (clicks, impressions)
        ):
            raise ValueError("Invalid page totals")
        rows.append(
            {"page": public_link(page), "clicks": int(clicks), "impressions": int(impressions)}
        )
    return {"site": site, "start": request["startDate"], "end": request["endDate"], "rows": rows}


def fetch(site: str, start: str, end: str, token: str):
    request = {
        "type": "web",
        "scope": "generativeAi",
        "dimensions": ["page"],
        "startDate": start,
        "endDate": end,
        "rowLimit": 100,
    }
    data = {"site": site, "request": request, "response": {}}
    performance(data)
    connection = HTTPSConnection("www.googleapis.com", timeout=20)
    try:
        path = "/webmasters/v3/sites/" + quote(site, safe="") + "/searchAnalytics/query"
        connection.request(
            "POST",
            path,
            body=json.dumps(request),
            headers={"Authorization": "Bearer " + token, "Content-Type": "application/json"},
        )
        response = connection.getresponse()
        if response.status != 200:
            raise ValueError(f"Search Console returned HTTP {response.status}")
        data["response"] = json.loads(response.read(2_000_000))
        performance(data)
        return data
    finally:
        connection.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site")
    parser.add_argument("start")
    parser.add_argument("end")
    args = parser.parse_args()
    token = getpass("Google OAuth access token with webmasters.readonly scope: ")
    try:
        print(json.dumps(fetch(args.site, args.start, args.end, token)))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
