"""CLI entry for training or updating the prototype bank."""

from __future__ import annotations

from pathlib import Path

from ..prototype.bank import PrototypeBank


def build_prototypes(graph_cache: Path) -> None:
    """Encode subgraphs and populate the prototype bank."""

    bank = PrototypeBank()
    _ = bank
    raise NotImplementedError("build_prototypes is pending implementation")


def main() -> None:
    """CLI wrapper for building prototypes."""

    raise NotImplementedError("build_prototypes.main is pending implementation")


if __name__ == "__main__":  # pragma: no cover
    main()
