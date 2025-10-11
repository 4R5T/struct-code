"""CLI entry for building repository graphs."""

from __future__ import annotations

from pathlib import Path

from ..graph.builder import GraphBuilder
from ..graph.parser import RepoParser
from ..graph.repo_loader import RepoLoader


def build_graph(repo_root: Path) -> None:
    """Build and cache a repository graph for the provided repository."""

    loader = RepoLoader()
    parser = RepoParser()
    builder = GraphBuilder()
    _ = (loader, parser, builder)
    raise NotImplementedError("build_graph is pending implementation")


def main() -> None:
    """CLI wrapper for building repository graphs."""

    raise NotImplementedError("build_graph.main is pending implementation")


if __name__ == "__main__":  # pragma: no cover
    main()
