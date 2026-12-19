"""One small helper: ask a local OpenAI-compatible model (llama.cpp, Ollama, LM Studio) for JSON.

Vigia keeps chats on the family's own machine, so the default endpoint is a local llama-server.
Standard library only, so the OpenClaw skill runs with a plain `python3`.
"""

import json
import os
import urllib.error
import urllib.request

BASE_URL = os.environ.get("VIGIA_LLM_URL", "http://127.0.0.1:8080/v1").rstrip("/")
MODEL = os.environ.get("VIGIA_LLM_MODEL", "vigia-brain")
TIMEOUT = float(os.environ.get("VIGIA_LLM_TIMEOUT", "180"))


class Unavailable(Exception):
    """The model could not be reached or did not answer in time: never read this as "no risk"."""


def ask_json(system, user, schema, max_tokens=700):
    """Return the parsed JSON answer, None if the model answered but not in JSON, or raise Unavailable."""
    body = {
        "model": MODEL,
        "temperature": 0,
        "max_tokens": max_tokens,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "response_format": {"type": "json_schema", "json_schema": {"name": "result", "schema": schema}},
    }
    req = urllib.request.Request(BASE_URL + "/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            content = json.load(r)["choices"][0]["message"]["content"]
    except (urllib.error.URLError, TimeoutError, OSError, KeyError, ValueError) as e:
        raise Unavailable(type(e).__name__) from e
    try:
        return json.loads(content)
    except ValueError:
        return None
