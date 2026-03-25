from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.request
from typing import Any


class OllamaClient:
    def __init__(
        self,
        model: str = "qwen3:8b",
        base_url: str = "http://127.0.0.1:11434",
        timeout_seconds: float = 60.0,
        verbose: bool = False,
    ) -> None:
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.verbose = verbose
        self._url_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def generate_json(self, prompt: str) -> dict[str, Any]:
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0},
        }
        started = time.monotonic()
        if self.verbose:
            print(f"Calling Ollama model {self.model} timeout={self.timeout_seconds:.1f}s")
        request = urllib.request.Request(
            f"{self.base_url}/api/generate",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        try:
            with self._url_opener.open(request, timeout=self.timeout_seconds) as response:
                body = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raise RuntimeError(format_http_error(exc)) from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"ollama request failed: {exc}") from exc
        finally:
            if self.verbose:
                elapsed = time.monotonic() - started
                print(f"Ollama call finished in {elapsed:.2f}s")
        raw_text = body.get("response", "")
        return extract_json_object(raw_text)


def extract_json_object(text: str) -> dict[str, Any]:
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if not match:
            raise RuntimeError(f"unable to extract JSON from LLM response: {text[:200]}")
        return json.loads(match.group(0))


def format_http_error(error: urllib.error.HTTPError) -> str:
    body = ""
    try:
        raw = error.read()
    except Exception:
        raw = b""
    if raw:
        try:
            body = raw.decode("utf-8", errors="replace").strip()
        except Exception:
            body = repr(raw[:500])

    message = f"ollama request failed: HTTP {error.code} {error.reason}"
    if body:
        message = f"{message}; body={body}"
    return message
