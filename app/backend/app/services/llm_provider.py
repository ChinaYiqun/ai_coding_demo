"""OpenAI-compatible LLM client with offline rule-based fallback."""
from __future__ import annotations

import json
import logging
from typing import Any, Dict, Optional

import httpx

from ..config import get_settings

logger = logging.getLogger(__name__)


class LLMUnavailable(RuntimeError):
    """Raised when LLM call fails or no key configured."""


class LLMProvider:
    """OpenAI Chat Completions compatible client.

    Calling code MUST handle LLMUnavailable to fall back to rule-based logic.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        client: Optional[httpx.AsyncClient] = None,
    ) -> None:
        s = get_settings()
        self.api_key = api_key if api_key is not None else s.openai_api_key
        self.base_url = (base_url or s.openai_base_url).rstrip("/")
        self.model = model or s.openai_model
        self._client = client
        self._owns_client = client is None
        self._timeout = s.request_timeout

    @property
    def enabled(self) -> bool:
        return bool(self.api_key)

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=self._timeout)
        return self._client

    async def aclose(self) -> None:
        if self._owns_client and self._client is not None:
            await self._client.aclose()
            self._client = None

    async def chat_json(
        self, system: str, user: str, *, temperature: float = 0.2
    ) -> Dict[str, Any]:
        """Call chat completions and parse JSON response.

        Raises LLMUnavailable if no API key or call fails.
        """
        if not self.enabled:
            raise LLMUnavailable("OPENAI_API_KEY not configured")

        client = await self._get_client()
        url = f"{self.base_url}/chat/completions"
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": temperature,
            "response_format": {"type": "json_object"},
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        try:
            r = await client.post(url, json=payload, headers=headers)
            r.raise_for_status()
            r.encoding = "utf-8"
            data = json.loads(r.text)
            content = data["choices"][0]["message"]["content"]
            return _parse_json_loose(content)
        except (httpx.HTTPError, KeyError, ValueError) as exc:
            logger.warning("LLM call failed, falling back: %s", exc)
            raise LLMUnavailable(str(exc)) from exc

    async def complete(
        self, system: str, user: str, *, temperature: float = 0.5
    ) -> str:
        """Call chat completions and return raw text response."""
        if not self.enabled:
            raise LLMUnavailable("OPENAI_API_KEY not configured")

        client = await self._get_client()
        url = f"{self.base_url}/chat/completions"
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": temperature,
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        try:
            r = await client.post(url, json=payload, headers=headers)
            r.raise_for_status()
            r.encoding = "utf-8"
            data = json.loads(r.text)
            return data["choices"][0]["message"]["content"]
        except (httpx.HTTPError, KeyError, ValueError) as exc:
            logger.warning("LLM complete failed: %s", exc)
            raise LLMUnavailable(str(exc)) from exc


def _parse_json_loose(text: str) -> Dict[str, Any]:
    """Tolerant JSON parser; strips ```json fences if present."""
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1] if "\n" in text else text
        if text.endswith("```"):
            text = text[: -3].rstrip()
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        text = text[start : end + 1]
    return json.loads(text)
