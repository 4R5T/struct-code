"""Unified interface for interacting with different LLM providers."""

from __future__ import annotations

from typing import Iterable, Protocol


class LLMBackend(Protocol):
    """Protocol representing an LLM inference backend."""

    def generate(self, prompts: Iterable[str], *, temperature: float = 0.0, top_p: float = 1.0) -> list[str]:
        """Generate completions for the provided prompts."""


class DummyBackend:
    """Fallback backend used for tests or scaffolding."""

    def generate(self, prompts: Iterable[str], *, temperature: float = 0.0, top_p: float = 1.0) -> list[str]:
        return [prompt for prompt in prompts]
