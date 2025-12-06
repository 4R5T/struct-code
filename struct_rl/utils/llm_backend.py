"""Unified interface for interacting with different LLM providers."""

from __future__ import annotations

import os
from typing import Iterable, Protocol


class LLMBackend(Protocol):
    """Protocol representing an LLM inference backend."""

    def generate(self, prompts: Iterable[str], *, temperature: float = 0.0, top_p: float = 1.0) -> list[str]:
        """Generate completions for the provided prompts."""


class DummyBackend:
    """Fallback backend used for tests or scaffolding."""

    def generate(self, prompts: Iterable[str], *, temperature: float = 0.0, top_p: float = 1.0) -> list[str]:
        return [prompt for prompt in prompts]


class OpenAIBackend:
    """Minimal OpenAI chat backend wrapper."""

    def __init__(self, api_key: str | None = None, model_name: str = "gpt-4o-mini") -> None:
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise RuntimeError("OPENAI_API_KEY is not set; pass api_key or set the env var.")
        self.model_name = model_name
        self._client = None

    def _ensure_client(self) -> None:
        if self._client is not None:
            return
        try:
            from openai import OpenAI
        except Exception as exc:  # pragma: no cover - dependency stub
            raise RuntimeError("Please install openai>=1.0.0 to use OpenAIBackend") from exc
        self._client = OpenAI(api_key=self.api_key)

    def generate(self, prompts: Iterable[str], *, temperature: float = 0.0, top_p: float = 1.0) -> list[str]:
        self._ensure_client()
        assert self._client is not None  # narrows type for the type checker
        outputs: list[str] = []
        for prompt in prompts:
            resp = self._client.chat.completions.create(
                model=self.model_name,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
                top_p=top_p,
            )
            content = getattr(resp.choices[0].message, "content", "") or ""
            outputs.append(content)
        return outputs


__all__ = ["LLMBackend", "DummyBackend", "OpenAIBackend"]
