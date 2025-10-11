"""Build heterogeneous repository graphs from parsed artifacts."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from .parser import ParsedFile


@dataclass(frozen=True)
class GraphNode:
    """A node in the heterogeneous repository graph."""

    identifier: str
    node_type: str
    features: dict[str, float]


@dataclass(frozen=True)
class GraphEdge:
    """A directional edge between two graph nodes."""

    src: str
    dst: str
    relation: str


@dataclass(frozen=True)
class RepoGraph:
    """Complete graph structure ready for downstream encoding."""

    nodes: tuple[GraphNode, ...]
    edges: tuple[GraphEdge, ...]


class GraphBuilder:
    """Turn parsed files into a heterogeneous graph with structural statistics."""

    def build(self, parsed_files: Iterable[ParsedFile]) -> RepoGraph:
        """Generate the repository graph from the parsed files."""

        raise NotImplementedError("GraphBuilder.build is pending implementation")
