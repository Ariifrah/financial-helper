"""Tiny OpenAI-compatible chat client (works with any provider exposing /chat/completions)."""
from __future__ import annotations

import httpx


class LLMError(RuntimeError):
    pass


class LLMClient:
    def __init__(self, api_key: str, base_url: str, model: str, token_param: str = "max_tokens", timeout: float = 30.0):
        self.api_key, self.base_url, self.model = api_key, base_url, model
        self.token_param, self.timeout = token_param, timeout

    def chat(self, system: str, user: str, max_tokens: int = 500, temperature: float = 0.2) -> str:
        payload = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "temperature": temperature,
            self.token_param: max_tokens,
        }
        try:
            r = httpx.post(
                f"{self.base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json=payload,
                timeout=self.timeout,
            )
        except httpx.HTTPError as exc:
            raise LLMError(f"LLM request failed: {exc.__class__.__name__}") from exc
        if r.status_code >= 400:
            raise LLMError(f"LLM returned HTTP {r.status_code}")  # never echo the body: may contain key hints
        try:
            content = r.json()["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise LLMError("Unexpected LLM response shape") from exc
        if not isinstance(content, str) or not content.strip():
            raise LLMError("LLM response did not contain usable text")
        return content.strip()
