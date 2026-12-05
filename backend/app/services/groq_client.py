from dataclasses import dataclass
import json
import logging
from typing import Any, AsyncIterator
import httpx
from fastapi import HTTPException, status

from app.core.config import settings

logger = logging.getLogger("devpilot.groq")

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"


@dataclass(frozen=True)
class GroqModelSpec:
    id: str
    context_window: int
    max_output_tokens: int


GROQ_MODELS: dict[str, GroqModelSpec] = {
    "openai/gpt-oss-120b": GroqModelSpec(
        id="openai/gpt-oss-120b", context_window=32768, max_output_tokens=4096
    ),
    "openai/gpt-oss-20b": GroqModelSpec(
        id="openai/gpt-oss-20b", context_window=32768, max_output_tokens=4096
    ),
    "qwen/qwen3.8-27b": GroqModelSpec(
        id="qwen/qwen3.8-27b", context_window=32768, max_output_tokens=4096
    ),
    "allam-2-7b": GroqModelSpec(
        id="allam-2-7b", context_window=8192, max_output_tokens=2048
    ),
}


def get_model_spec(model_id: str | None = None) -> GroqModelSpec:
    target = model_id or settings.groq_default_model
    if target in GROQ_MODELS:
        return GROQ_MODELS[target]
    return GroqModelSpec(id=target, context_window=8192, max_output_tokens=2048)


class GroqClient:
    """Centralized backend-only Groq API client with retries, timeouts, and usage tracking."""

    def _require_api_key(self) -> str:
        if not settings.groq_api_key or not settings.groq_api_key.strip():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="GROQ_API_KEY is not configured on the backend.",
            )
        return settings.groq_api_key.strip()

    async def chat_completion(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        temperature: float = 0.2,
        max_tokens: int | None = None,
    ) -> dict[str, Any]:
        api_key = self._require_api_key()
        spec = get_model_spec(model)
        payload = {
            "model": spec.id,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": min(max_tokens or spec.max_output_tokens, spec.max_output_tokens),
            "stream": False,
        }
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        last_error: Exception | None = None
        for attempt in range(2):
            try:
                async with httpx.AsyncClient(timeout=settings.groq_timeout_seconds) as client:
                    res = await client.post(GROQ_API_URL, json=payload, headers=headers)
                if res.status_code == 429:
                    if attempt == 0:
                        continue
                    raise HTTPException(
                        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                        detail="Groq API rate limit exceeded. Please retry shortly.",
                    )
                if res.status_code >= 500:
                    if attempt == 0:
                        continue
                    raise HTTPException(
                        status_code=status.HTTP_502_BAD_GATEWAY,
                        detail="Groq API upstream error.",
                    )
                if res.status_code >= 400:
                    raise HTTPException(
                        status_code=status.HTTP_502_BAD_GATEWAY,
                        detail=f"Groq API rejected request ({res.status_code}).",
                    )

                data = res.json()
                choice = data["choices"][0]["message"]["content"]
                usage = data.get("usage", {})
                logger.info(
                    "groq_completion model=%s total_tokens=%s",
                    spec.id,
                    usage.get("total_tokens", 0),
                )
                return {
                    "content": choice,
                    "model": data.get("model", spec.id),
                    "usage": {
                        "prompt_tokens": usage.get("prompt_tokens", 0),
                        "completion_tokens": usage.get("completion_tokens", 0),
                        "total_tokens": usage.get("total_tokens", 0),
                    },
                }
            except httpx.TimeoutException as exc:
                last_error = exc
                if attempt == 0:
                    continue
            except HTTPException:
                raise
            except Exception as exc:
                last_error = exc
                break

        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail=f"Groq API request failed: {type(last_error).__name__ if last_error else 'Unknown'}",
        )

    async def stream_chat_completion(
        self,
        messages: list[dict[str, str]],
        model: str | None = None,
        temperature: float = 0.2,
    ) -> AsyncIterator[str]:
        api_key = self._require_api_key()
        spec = get_model_spec(model)
        payload = {
            "model": spec.id,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": spec.max_output_tokens,
            "stream": True,
        }
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        async with httpx.AsyncClient(timeout=settings.groq_timeout_seconds) as client:
            async with client.stream("POST", GROQ_API_URL, json=payload, headers=headers) as res:
                if res.status_code == 429:
                    raise HTTPException(
                        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                        detail="Groq API rate limit exceeded.",
                    )
                if res.status_code >= 400:
                    raise HTTPException(
                        status_code=status.HTTP_502_BAD_GATEWAY,
                        detail=f"Groq streaming failed ({res.status_code}).",
                    )
                async for line in res.aiter_lines():
                    if not line.startswith("data: "):
                        continue
                    raw = line[6:].strip()
                    if raw == "[DONE]":
                        break
                    try:
                        chunk = json.loads(raw)
                        delta = chunk["choices"][0]["delta"].get("content")
                        if delta:
                            yield delta
                    except (json.JSONDecodeError, KeyError, IndexError):
                        continue


groq_client = GroqClient()
