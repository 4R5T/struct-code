"""Prompt construction helpers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping, Sequence

from ..prototype.scaffold import Scaffold


@dataclass
class PromptContext:
    """Data required to assemble an LLM prompt."""

    anchor_code: str
    scaffold: Scaffold
    symbol_table: Mapping[str, str]


class PromptBuilder:
    """Build prompts combining scaffolds and repository context."""

    def build(self, context: PromptContext) -> str:
        """Return a formatted prompt string for the LLM backend."""

        raise NotImplementedError("PromptBuilder.build is pending implementation")

    def batch(self, contexts: Sequence[PromptContext]) -> list[str]:
        """Produce multiple prompts in one call when desired."""

        return [self.build(context) for context in contexts]
