"""Incremental graph updates after applying repository patches."""

from __future__ import annotations

from typing import Iterable

from .builder import RepoGraph
from .parser import ParsedFile


class GraphUpdater:
    """Apply incremental updates to a cached repository graph."""

    def update(self, graph: RepoGraph, parsed_delta: Iterable[ParsedFile]) -> RepoGraph:
        """Return a new graph reflecting the applied delta."""

        raise NotImplementedError("GraphUpdater.update is pending implementation")
