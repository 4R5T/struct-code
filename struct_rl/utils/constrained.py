"""Constrained decoding and post-processing helpers."""

from __future__ import annotations

from typing import Iterable


class ConstrainedDecoder:
    """Apply decoding constraints to LLM outputs."""

    def decode(self, prompts: Iterable[str], max_attempts: int = 1) -> list[str]:
        """Return decoded candidates satisfying structural constraints."""

        raise NotImplementedError("ConstrainedDecoder.decode is pending implementation")
