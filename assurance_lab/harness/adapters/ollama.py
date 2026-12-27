"""One bounded, loopback-only model. No proxy, redirects, tool execution or downloads."""

import json
from http.client import HTTPConnection, HTTPException
from threading import BoundedSemaphore

MODEL = "gemma3:4b"
_SLOT = BoundedSemaphore(1)


class Ollama:
    name = MODEL

    def __init__(self, timeout=75):
        self.timeout = timeout

    def complete(self, system, data, schema, tokens):
        if not _SLOT.acquire(blocking=False):
            raise ValueError("The local model is busy. Try again or choose Rules.")
        conn = HTTPConnection("127.0.0.1", 11434, timeout=self.timeout)
        try:
            body = {
                "model": self.name,
                "stream": False,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": json.dumps(data, ensure_ascii=False)},
                ],
                "format": schema,
                "options": {"temperature": 0, "seed": 17, "num_ctx": 4096, "num_predict": tokens},
            }
            conn.request(
                "POST", "/api/chat", json.dumps(body), {"Content-Type": "application/json"}
            )
            response = conn.getresponse()
            if response.status != 200:
                raise ValueError("Local model unavailable")
            result = json.loads(response.read(65537))
            if result.get("done") is not True or result.get("done_reason") == "length":
                raise ValueError("Incomplete generation")
            if result.get("model") != self.name or result["message"].get("tool_calls"):
                raise ValueError("Unexpected model response")
            return json.loads(result["message"]["content"])
        except (OSError, HTTPException, ValueError, KeyError, TypeError, AttributeError) as exc:
            raise ValueError(
                "Gemma could not finish. Check local Ollama and gemma3:4b, or choose Rules."
            ) from exc
        finally:
            conn.close()
            _SLOT.release()
