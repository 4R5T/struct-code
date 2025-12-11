"""High-level graph interface - single entry point for repo analysis."""

from __future__ import annotations

from collections import deque
from collections.abc import Iterator, Sequence
from pathlib import Path

from struct_code.graph.builder import GraphBuilder, GraphData, GraphEdge, GraphNode
from struct_code.graph.loader import RepoLoader
from struct_code.graph.parser import ParsedModule, RepoParser
from struct_code.graph.updater import GraphDelta, GraphUpdater


class RepoGraph:
    """Complete repository graph with incremental update support.

    Usage:
        # From local path
        graph = RepoGraph.from_path("path/to/repo")

        # From git
        graph = RepoGraph.from_git("https://github.com/user/repo.git")

        # Update after file changes
        graph.update(added=[...], updated=[...], removed=[...])
    """

    def __init__(self, data: GraphData) -> None:
        self.data = data
        self.updater = GraphUpdater()

    @classmethod
    def from_path(
        cls,
        path: Path | str,
        include_globs: Sequence[str] | None = None,
        exclude_globs: Sequence[str] | None = None,
        relation_whitelist: Sequence[str] | None = None,
    ) -> RepoGraph:
        """Build graph from local repository path.

        Args:
            path: Repository root directory
            include_globs: File patterns to include (default: ["**/*.py"])
            exclude_globs: File patterns to exclude
            relation_whitelist: Only include these relation types

        Returns:
            RepoGraph with complete analysis
        """
        path = Path(path) if isinstance(path, str) else path

        # Pipeline
        loader = RepoLoader(
            include_globs=include_globs or ("**/*.py",),
            exclude_globs=exclude_globs,
        )
        snapshot = loader.run(path)

        parser = RepoParser()
        parse_output = parser.run(snapshot)

        builder = GraphBuilder(relation_whitelist=relation_whitelist)
        graph_data = builder.run(parse_output)

        return cls(graph_data)

    @classmethod
    def from_git(
        cls,
        url: str,
        branch: str = "main",
        include_globs: Sequence[str] | None = None,
        exclude_globs: Sequence[str] | None = None,
        relation_whitelist: Sequence[str] | None = None,
        cleanup: bool = True,
    ) -> RepoGraph:
        """Build graph from git repository.

        Args:
            url: Git repository URL
            branch: Branch to clone
            include_globs: File patterns to include (default: ["**/*.py"])
            exclude_globs: File patterns to exclude
            relation_whitelist: Only include these relation types
            cleanup: Remove clone after analysis

        Returns:
            RepoGraph with complete analysis
        """
        # Pipeline
        loader = RepoLoader(
            include_globs=include_globs or ("**/*.py",),
            exclude_globs=exclude_globs,
        )
        snapshot = loader.run_from_git(url, branch=branch, cleanup=cleanup)

        parser = RepoParser()
        parse_output = parser.run(snapshot)

        builder = GraphBuilder(relation_whitelist=relation_whitelist)
        graph_data = builder.run(parse_output)

        return cls(graph_data)

    def update(
        self,
        added: Sequence[ParsedModule] = (),
        updated: Sequence[ParsedModule] = (),
        removed: Sequence[str] = (),
    ) -> None:
        """Update graph incrementally.

        Args:
            added: Newly added modules
            updated: Modified modules
            removed: Removed module paths
        """
        delta = GraphDelta(
            added=tuple(added),
            updated=tuple(updated),
            removed=tuple(removed),
        )
        self.data = self.updater.run(self.data, delta)

    @property
    def nodes(self):
        """Access graph nodes by type."""
        return self.data.nodes

    @property
    def edges(self):
        """Access graph edges by relation type."""
        return self.data.edges

    @property
    def metadata(self):
        """Access graph metadata."""
        return self.data.metadata

    def to_dict(self):
        """Convert to dictionary for serialization."""
        return self.data.to_dict()

    def __repr__(self) -> str:
        return (
            f"RepoGraph("
            f"nodes={self.metadata['num_nodes']}, "
            f"edges={self.metadata['num_edges']}, "
            f"modules={self.metadata['num_modules']})"
        )

    # ------------------------------------------------------------------ #
    # Subgraph helpers
    # ------------------------------------------------------------------ #

    @staticmethod
    def _iter_edges(
        graph: GraphData, relation_whitelist: set[str] | None = None
    ) -> Iterator[tuple[str, str, GraphEdge]]:
        """Yield edges (relation_type, neighbor_id, edge) keyed by both directions."""
        allowed = relation_whitelist or set(graph.edges.keys())
        for relation, edges in graph.edges.items():
            if relation not in allowed:
                continue
            for edge in edges:
                yield relation, edge.target_id, edge
                yield relation, edge.source_id, edge

    @staticmethod
    def _build_node_index(graph: GraphData) -> dict[str, GraphNode]:
        """Map node_id -> GraphNode for quick lookup."""
        index: dict[str, GraphNode] = {}
        for nodes in graph.nodes.values():
            for node in nodes:
                index[node.node_id] = node
        return index

    def extract_subgraph(
        self,
        root_id: str,
        max_depth: int = 2,
        relation_whitelist: Sequence[str] | None = None,
        node_types: Sequence[str] | None = None,
        max_nodes: int | None = None,
        max_edges: int | None = None,
        include_attributes: bool = True,
    ) -> GraphData:
        """BFS extract a bounded subgraph for a root node."""
        graph_data = self.data
        relation_filter = set(relation_whitelist or ())
        node_type_filter = set(node_types or ())

        node_index = self._build_node_index(graph_data)
        if root_id not in node_index:
            raise ValueError(f"root_id {root_id!r} not found in graph")

        queue: deque[tuple[str, int]] = deque([(root_id, 0)])
        visited: set[str] = set()

        sub_nodes: dict[str, list[GraphNode]] = {k: [] for k in graph_data.nodes}
        sub_edges: dict[str, list[GraphEdge]] = {k: [] for k in graph_data.edges}
        edge_seen: set[tuple[str, str, str]] = set()

        def _should_keep_node(node: GraphNode) -> bool:
            return not node_type_filter or node.node_type in node_type_filter

        while queue:
            node_id, depth = queue.popleft()
            if node_id in visited or depth > max_depth:
                continue
            visited.add(node_id)

            node = node_index.get(node_id)
            if node and _should_keep_node(node):
                attrs = node.attributes if include_attributes else {}
                sub_nodes[node.node_type].append(
                    GraphNode(
                        node_id=node.node_id,
                        node_type=node.node_type,
                        name=node.name,
                        attributes=dict(attrs),
                    )
                )
                if max_nodes and sum(len(v) for v in sub_nodes.values()) >= max_nodes:
                    break

            for relation, neighbor_id, edge in self._iter_edges(
                graph_data, relation_filter or None
            ):
                if neighbor_id != node_id and edge.source_id != node_id and edge.target_id != node_id:
                    continue

                if neighbor_id not in visited:
                    queue.append((neighbor_id, depth + 1))

                src = edge.source_id
                tgt = edge.target_id
                src_node = node_index.get(src)
                tgt_node = node_index.get(tgt)
                if not src_node or not tgt_node:
                    continue
                if not _should_keep_node(src_node) or not _should_keep_node(tgt_node):
                    continue

                edge_key = (relation, src, tgt)
                if edge_key in edge_seen:
                    continue

                attrs = edge.attributes if include_attributes else {}
                sub_edges[relation].append(
                    GraphEdge(
                        source_id=src,
                        target_id=tgt,
                        relation_type=relation,
                        attributes=dict(attrs),
                    )
                )
                edge_seen.add(edge_key)

                if max_edges and sum(len(v) for v in sub_edges.values()) >= max_edges:
                    break

        metadata = {
            "root_id": root_id,
            "max_depth": max_depth,
            "relation_whitelist": sorted(relation_filter) if relation_filter else None,
            "node_types": sorted(node_type_filter) if node_type_filter else None,
            "include_attributes": include_attributes,
        }

        return GraphData(nodes=sub_nodes, edges=sub_edges, metadata=metadata)


def format_subgraph_text(subgraph: GraphData) -> str:
    """Serialize a small subgraph into a readable string for debugging/prompting."""
    lines = ["# Repository subgraph"]
    for node_type, nodes in subgraph.nodes.items():
        for node in nodes:
            line = f"[{node_type}] {node.node_id}"
            if node.attributes:
                line += f" | attrs={node.attributes}"
            lines.append(line)
    for rel, edges in subgraph.edges.items():
        for edge in edges:
            line = f"[{rel}] {edge.source_id} -> {edge.target_id}"
            if edge.attributes:
                line += f" | attrs={edge.attributes}"
            lines.append(line)
    return "\n".join(lines)


__all__ = ["RepoGraph", "format_subgraph_text"]
