"""Phase 10: provider-agnostic LLM interface.

``generate(system, user, max_tokens, temperature) -> LLMResult``. Implementations:

- ``OllamaClient``: local ollama server (POST {base_url}/api/chat, JSON mode).
- ``OpenAICompatibleClient``: any /chat/completions API (hosted APIs, vLLM on a
  college GPU). The key is read from the environment variable named in
  ``rag.llm.api_key_env`` (value lives in .env, never in the repo).
- ``ReplayClient``: returns saved texts keyed by a hash of (system, user). Used by
  the tests and as the presentation fallback; it never calls a network.

Switching provider is a config change (``rag.llm.provider``). Both HTTP clients
take an optional ``httpx`` transport so the tests can run without a network.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class LLMResult:
    text: str
    model: str
    provider: str
    latency_s: float
    prompt_tokens: int | None = None
    completion_tokens: int | None = None


class LLMError(RuntimeError):
    """The provider could not be reached or returned an unusable response."""


class LLMClient(Protocol):
    provider: str
    model: str

    def generate(self, system: str, user: str, max_tokens: int, temperature: float) -> LLMResult: ...


def request_key(system: str, user: str) -> str:
    return hashlib.sha256(json.dumps([system, user]).encode()).hexdigest()


class ReplayClient:
    provider = "replay"

    def __init__(self, responses: dict[str, str] | None = None, model: str = "replay",
                 path: str | Path | None = None) -> None:
        self.model = model
        self.responses = dict(responses or {})
        if path is not None and Path(path).exists():
            self.responses.update(json.loads(Path(path).read_text(encoding="utf-8")))
        self.calls: list[str] = []

    def add(self, system: str, user: str, text: str) -> None:
        self.responses[request_key(system, user)] = text

    def generate(self, system: str, user: str, max_tokens: int, temperature: float) -> LLMResult:
        key = request_key(system, user)
        self.calls.append(key)
        if key not in self.responses:
            raise LLMError(f"no replay response for request {key[:12]}")
        return LLMResult(self.responses[key], self.model, self.provider, 0.0)


class _HTTPClient:
    provider = "http"

    def __init__(self, base_url: str, model: str, timeout_s: float = 120.0, transport=None) -> None:
        import httpx

        self.base_url = base_url.rstrip("/")
        self.model = model
        self._client = httpx.Client(timeout=timeout_s, transport=transport)

    def _post(self, url: str, body: dict, headers: dict | None = None) -> dict:
        import httpx

        try:
            r = self._client.post(url, json=body, headers=headers or {})
            r.raise_for_status()
            return r.json()
        except (httpx.HTTPError, ValueError) as e:
            raise LLMError(f"{self.provider} request failed: {e}") from e


class OllamaClient(_HTTPClient):
    provider = "ollama"

    def generate(self, system: str, user: str, max_tokens: int, temperature: float) -> LLMResult:
        t0 = time.perf_counter()
        data = self._post(f"{self.base_url}/api/chat", {
            "model": self.model, "stream": False, "format": "json",
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "options": {"temperature": temperature, "num_predict": max_tokens},
        })
        try:
            text = data["message"]["content"]
        except (KeyError, TypeError) as e:
            raise LLMError(f"unexpected ollama response: {str(data)[:200]}") from e
        return LLMResult(text, data.get("model", self.model), self.provider, time.perf_counter() - t0,
                         data.get("prompt_eval_count"), data.get("eval_count"))


class OpenAICompatibleClient(_HTTPClient):
    provider = "openai_compatible"

    def __init__(self, base_url: str, model: str, api_key_env: str = "ENGINEIQ_LLM_KEY",
                 timeout_s: float = 120.0, transport=None, json_mode: bool = True) -> None:
        super().__init__(base_url, model, timeout_s, transport)
        self.api_key = os.environ.get(api_key_env, "")
        self.json_mode = json_mode

    def generate(self, system: str, user: str, max_tokens: int, temperature: float) -> LLMResult:
        body: dict = {"model": self.model, "max_tokens": max_tokens, "temperature": temperature,
                      "messages": [{"role": "system", "content": system},
                                   {"role": "user", "content": user}]}
        if self.json_mode:
            body["response_format"] = {"type": "json_object"}
        headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
        t0 = time.perf_counter()
        data = self._post(f"{self.base_url}/chat/completions", body, headers)
        try:
            text = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as e:
            raise LLMError(f"unexpected response: {str(data)[:200]}") from e
        usage = data.get("usage") or {}
        return LLMResult(text, data.get("model", self.model), self.provider, time.perf_counter() - t0,
                         usage.get("prompt_tokens"), usage.get("completion_tokens"))


def make_client(llm_cfg: dict, provider: str | None = None) -> LLMClient:
    provider = provider or llm_cfg.get("provider", "replay")
    model = str(llm_cfg.get("model", ""))
    if provider == "replay":
        return ReplayClient(path=llm_cfg.get("replay_file"))
    if not model or model == "TBD":
        raise ValueError("set rag.llm.model in configs/base.yaml before using a real provider")
    if provider == "ollama":
        return OllamaClient(llm_cfg.get("base_url", "http://127.0.0.1:11434"), model,
                            float(llm_cfg.get("timeout_s", 120)))
    if provider == "openai_compatible":
        return OpenAICompatibleClient(
            llm_cfg["base_url"],
            model,
            llm_cfg.get("api_key_env", "ENGINEIQ_LLM_KEY"),
            float(llm_cfg.get("timeout_s", 120)),
            json_mode=bool(llm_cfg.get("json_mode", True)),
        )
    raise ValueError(f"unknown LLM provider: {provider}")
