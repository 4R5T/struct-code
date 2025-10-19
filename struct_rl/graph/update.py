"""Incremental graph updates after applying repository patches."""

from __future__ import annotations

from typing import Iterable, Mapping, Sequence

GraphData = Mapping[str, object]
ParsedModule = Mapping[str, object]


class GraphUpdater:
    """Apply deltas to an existing graph."""

    def __init__(self) -> None:
        pass

    def run(self, graph: GraphData, added: Sequence[ParsedModule], updated: Sequence[ParsedModule], removed: Iterable[str]) -> GraphData:
        """Return a new graph that includes added/updated modules and drops removed paths."""

        raise NotImplementedError("GraphUpdater.run is pending implementation")
