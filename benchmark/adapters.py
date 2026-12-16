"""Provider-agnostic agent adapter interface for live ECCMI runs.

The benchmark never stores or prints credentials. An operator supplies an
OpenAI-compatible endpoint, a model id and the NAME of an environment variable
holding the key. No paid API is required by the benchmark; the operator's own
allowance or a local model is used.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass


class AgentAdapter:
    """Minimal interface any agent implementation can satisfy."""

    def speak(self, system: str, user: str, max_tokens: int = 64) -> dict:
        raise NotImplementedError

    def act(self, state: dict) -> dict:
        raise NotImplementedError


@dataclass
class OpenAICompatibleAdapter(AgentAdapter):
    base_url: str
    model: str
    api_key_env: str
    extra_headers: dict | None = None
    timeout_s: int = 90

    def _key(self) -> str:
        key = os.environ.get(self.api_key_env, "")
        if not key:
            raise RuntimeError(f"missing credential env var: {self.api_key_env}")
        return key

    def chat(self, system: str, user: str, max_tokens: int = 64, temperature: float = 0.0) -> dict:
        payload = {"model": self.model, "max_tokens": max_tokens,
                   "temperature": temperature,
                   "messages": [{"role": "system", "content": system},
                                {"role": "user", "content": user}]}
        headers = {"Authorization": "Bearer " + self._key(),
                   "Content-Type": "application/json",
                   "User-Agent": "eccmi-bench/0.1"}
        if self.extra_headers:
            headers.update(self.extra_headers)
        req = urllib.request.Request(self.base_url.rstrip("/") + "/chat/completions",
                                     data=json.dumps(payload).encode(), method="POST",
                                     headers=headers)
        t0 = time.monotonic()
        status, raw = None, ""
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_s) as resp:
                status = resp.status
                raw = resp.read().decode(errors="replace")
        except urllib.error.HTTPError as exc:
            status = exc.code
            raw = exc.read().decode(errors="replace")
        except Exception as exc:  # noqa: BLE001
            raw = json.dumps({"client_error": f"{type(exc).__name__}: {exc}"})
        latency_ms = int((time.monotonic() - t0) * 1000)
        try:
            data = json.loads(raw)
        except Exception:  # noqa: BLE001
            data = {"unparsable": raw[:200]}
        text, usage, err = "", {}, None
        if isinstance(data, dict) and data.get("choices"):
            ch = data["choices"][0]
            msg = ch.get("message") or {}
            text = (msg.get("content") or "").strip()
            usage = data.get("usage") or {}
        else:
            err = str(data.get("error") or data.get("client_error") or raw[:200])[:300]
        return {"model": self.model, "status": status, "latency_ms": latency_ms,
                "text": text, "usage": usage, "error": err}

    def speak(self, system: str, user: str, max_tokens: int = 64) -> dict:
        return self.chat(system, user, max_tokens=max_tokens)

    def act(self, state: dict) -> dict:
        raise NotImplementedError("live task adapter is provided by the operator")
