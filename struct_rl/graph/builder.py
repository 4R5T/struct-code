"""Build heterogeneous repository graphs from parsed artifacts."""

from __future__ import annotations

from typing import Iterable, Mapping, Sequence

ParsedModule = Mapping[str, object]
ParseOutput = Mapping[str, object]
GraphData = Mapping[str, object]
GraphDelta = Mapping[str, object]


class GraphBuilder:
    """Assemble graph-friendly structures from parsed modules."""

    def __init__(self, relation_whitelist: Sequence[str] | None = None) -> None:
        self._relation_whitelist = tuple(relation_whitelist or ())

    def run(self, parse_output: ParseOutput) -> GraphData:
        """Turn the full parse output into nodes, edges, and metadata."""

        raise NotImplementedError("GraphBuilder.run is pending implementation")

    def build_from_modules(self, modules: Iterable[ParsedModule]) -> GraphData:
        """Construct a graph from a subset of parsed modules."""

        raise NotImplementedError("GraphBuilder.build_from_modules is pending implementation")

    def apply_delta(self, graph: GraphData, delta: GraphDelta) -> GraphData:
        """Patch an existing graph using a delta structure."""

        raise NotImplementedError("GraphBuilder.apply_delta is pending implementation")
