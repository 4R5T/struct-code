"""CLI entry for batch evaluation of structural metrics."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable


def batch_evaluate(graph_paths: Iterable[Path]) -> None:
    """Run structural evaluation across multiple repositories."""

    _ = graph_paths
    raise NotImplementedError("batch_evaluate is pending implementation")


def main() -> None:
    """CLI wrapper for batch evaluation."""

    raise NotImplementedError("batch_eval.main is pending implementation")


if __name__ == "__main__":  # pragma: no cover
    main()
