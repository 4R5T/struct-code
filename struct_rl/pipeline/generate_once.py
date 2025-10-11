"""CLI entry for a single prototype-conditioned generation pass."""

from __future__ import annotations

from pathlib import Path

from ..prototype.bank import PrototypeBank
from ..prototype.scaffold import ScaffoldBuilder
from ..utils.constrained import ConstrainedDecoder
from ..utils.llm_backend import DummyBackend
from ..utils.prompt import PromptBuilder, PromptContext


def generate_once(repo_root: Path, anchor: str) -> None:
    """Retrieve a prototype, generate candidates, and select the best patch."""

    bank = PrototypeBank()
    scaffold_builder = ScaffoldBuilder()
    prompt_builder = PromptBuilder()
    decoder = ConstrainedDecoder()
    backend = DummyBackend()
    _ = (bank, scaffold_builder, prompt_builder, decoder, backend, anchor)
    raise NotImplementedError("generate_once is pending implementation")


def main() -> None:
    """CLI wrapper for the single generation pipeline."""

    raise NotImplementedError("generate_once.main is pending implementation")


if __name__ == "__main__":  # pragma: no cover
    main()
