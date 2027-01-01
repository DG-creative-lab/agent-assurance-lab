"""Explicit personal or visitor-funded chat. Keys never enter domain inputs."""

import json
import os
import re
import stat
from http.client import HTTPException, HTTPSConnection
from pathlib import Path

from ...contracts import InvalidProviderCredentials

# Shared by planning, OpenAI evaluations and the research probes wired in bootstrap.
MODEL = "gpt-6.1-terra"
LABEL = "GPT-6.1 Terra"


def valid(value, provider):
    return (
        isinstance(value, str)
        and bool(re.fullmatch(r"sk-[A-Za-z0-9_-]{30,512}", value))
        and provider in {"openai", "openrouter"}
        and value.startswith("sk-or-") == (provider == "openrouter")
    )


def _private(path):
    if path.is_symlink() or not path.is_file():
        return ""
    info = path.stat()
    if info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) & 0o077 or info.st_size > 65536:
        return ""
    return path.read_text(encoding="utf-8")


def development_key(path: Path):
    """Read one exact entry. No shell evaluation, inherited variables or recursive includes."""
    try:
        config = _private(path)
        link = re.search(r"^OPENAI_KEY_FILE=(/[^\r\n]+)$", config, re.MULTILINE)
        if link:
            config = _private(Path(link[1]))
        matches = re.findall(r"^OPENAI_API_KEY=(sk-[A-Za-z0-9_-]+)$", config, re.MULTILINE)
        if len(matches) == 1 and valid(matches[0], "openai"):
            return matches[0]
    except (OSError, UnicodeError):
        pass
    return None


def post(host, path, data, key=None, *, organization=None):
    connection = HTTPSConnection(host, timeout=45)
    headers = {"Content-Type": "application/json"}
    if organization:
        headers["OpenAI-Organization"] = organization
    if key:
        headers["Authorization"] = "Bearer " + key
    try:
        connection.request("POST", path, json.dumps(data), headers)
        response = connection.getresponse()
        if response.status in (401, 403):
            raise ValueError("Provider refused the connection. Check the key and model access.")
        if response.status in (402, 429):
            raise ValueError("Provider limit reached. Check the account budget or use Rules.")
        if response.status != 200:
            raise ValueError("Provider request failed. Check usage before retrying.")
        raw = response.read(131073)
        if len(raw) > 131072:
            raise ValueError("Provider response too large.")
        return json.loads(raw)
    except (HTTPException, OSError, UnicodeError, json.JSONDecodeError):
        raise ValueError("No usable provider response. Check usage before retrying.") from None
    finally:
        connection.close()


class LiveModel:
    name = MODEL

    def __init__(self, provider, key, *, organization=None, study_model=None):
        if study_model is not None:
            if provider != "openai" or not re.fullmatch(
                r"[A-Za-z0-9][A-Za-z0-9._:-]{0,127}", study_model
            ):
                raise ValueError("Expected an OpenAI comparison model ID.")
            self.name = study_model
        if organization is not None and (
            provider != "openai" or not re.fullmatch(r"org-[A-Za-z0-9_-]{1,128}", organization)
        ):
            raise ValueError("Expected an OpenAI organization ID.")
        self.organization = organization
        if not valid(key, provider):
            raise ValueError("Connect a valid key for the selected provider.")
        self.provider = provider
        self._key = key
        self.usage = {"requests": 0, "input_tokens": 0, "output_tokens": 0}
        self.served_models = set()
        self.last_served_model = None

    def complete(self, system, data, schema, tokens):
        form = {"type": "json_schema", "name": "investigation", "strict": True, "schema": schema}
        prompt = json.dumps(data, ensure_ascii=False)
        limit = tokens + 1200
        try:
            if self.provider == "openai":
                result = post(
                    "api.openai.com",
                    "/v1/responses",
                    {
                        "model": self.name,
                        "instructions": system,
                        "input": prompt,
                        "reasoning": {"effort": "low"},
                        "max_output_tokens": limit,
                        "text": {"format": form},
                        "store": False,
                    },
                    self._key,
                    organization=self.organization,
                )
                self.usage["requests"] += 1
                self.last_served_model = result.get("model")
                if isinstance(self.last_served_model, str) and self.last_served_model:
                    self.served_models.add(self.last_served_model)
                for field in ("input_tokens", "output_tokens"):
                    count = result.get("usage", {}).get(field)
                    if type(count) is int and count > 0:
                        self.usage[field] += count
                if result["status"] != "completed":
                    raise ValueError
                messages = [v for v in result["output"] if v["type"] != "reasoning"]
                if len(messages) != 1 or messages[0]["type"] != "message":
                    raise ValueError
                parts = messages[0]["content"]
                if len(parts) != 1 or parts[0]["type"] != "output_text":
                    raise ValueError
                content = parts[0]["text"]
            else:
                result = post(
                    "openrouter.ai",
                    "/api/v1/chat/completions",
                    {
                        "model": "openai/" + MODEL,
                        "messages": [
                            {"role": "system", "content": system},
                            {"role": "user", "content": prompt},
                        ],
                        "provider": {
                            "only": ["openai"],
                            "allow_fallbacks": False,
                            "require_parameters": True,
                        },
                        "reasoning": {"effort": "low"},
                        "max_tokens": limit,
                        "response_format": {
                            "type": "json_schema",
                            "json_schema": {k: v for k, v in form.items() if k != "type"},
                        },
                    },
                    self._key,
                )
                choice = result["choices"][0]
                if choice["finish_reason"] != "stop" or choice["message"].get("tool_calls"):
                    raise ValueError
                content = choice["message"]["content"]
            parsed = json.loads(content)
            if self._key in json.dumps(parsed):
                raise ValueError
            return parsed
        except (KeyError, IndexError, TypeError, AttributeError, ValueError):
            raise ValueError(
                "Live draft unavailable. Check model access and usage before retrying, or choose Rules."
            ) from None


def serpapi_key(path: Path):
    """Server-side personal configuration only. Never follow OPENAI_KEY_FILE for SerpApi."""
    try:
        entries = re.findall(r"^SERPAPI_API_KEY=([a-fA-F0-9]{64})$", _private(path), re.MULTILINE)
        return entries[0] if len(entries) == 1 else None
    except (OSError, UnicodeError):
        return None


def serpapi_free_only(path: Path):
    """An explicit local restriction applies only to the workspace's own search key."""
    try:
        return bool(re.search(r"^SERPAPI_FREE_ONLY=1$", _private(path), re.MULTILINE))
    except (OSError, UnicodeError):
        return True


def probe_key(provider, configured, credentials):
    if configured:
        if credentials:
            raise PermissionError
        return configured
    route, auth, handle = credentials or (None, None, None)
    if route != provider or handle or not auth or not auth.startswith("Bearer "):
        raise InvalidProviderCredentials
    key = auth[7:]
    if (provider == "openai" and valid(key, "openai")) or (
        provider == "serpapi" and re.fullmatch("[a-fA-F0-9]{64}", key)
    ):
        return key
    raise InvalidProviderCredentials
