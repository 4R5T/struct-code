"""Incremental graph updates for code repository changes."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from struct_code.graph.builder import GraphBuilder, GraphData
from struct_code.graph.parser import ParsedModule


@dataclass
class GraphDelta:
    """Changes to apply: added/updated/removed modules."""

    added: tuple[ParsedModule, ...] = ()
    updated: tuple[ParsedModule, ...] = ()
    removed: tuple[str, ...] = ()


class GraphUpdater:
    """Apply incremental updates to graphs instead of full rebuild."""

    def __init__(self) -> None:
        self._builder = GraphBuilder()

    def run(self, graph: GraphData, delta: GraphDelta) -> GraphData:
        """Apply delta to update graph."""
        changed_file_ids = set(delta.removed)
        changed_file_ids.update(m.relative_path for m in delta.updated)
        changed_file_ids.update(m.relative_path for m in delta.added)

        if not changed_file_ids:
            return graph

        self._remove_changed_content(graph, changed_file_ids)

        # Rebuild with all modules (changed + stubs) for import resolution
        all_new_modules = list(delta.added) + list(delta.updated)
        unchanged_file_ids = {
            n.node_id for n in graph.nodes["file"]
            if n.node_id not in changed_file_ids
        }

        for file_id in unchanged_file_ids:
            all_new_modules.append(
                ParsedModule(
                    file_path=file_id,
                    relative_path=file_id,
                    content="",
                    nodes=(),
                    imports=(),
                    calls=(),
                    inheritance=(),
                )
            )

        if all_new_modules:
            new_graph = self._builder.build_from_modules(all_new_modules)
            self._merge_graphs(graph, new_graph)
            self._deduplicate_file_nodes(graph)

        graph.metadata["num_nodes"] = sum(len(nodes) for nodes in graph.nodes.values())
        graph.metadata["num_edges"] = sum(len(edges) for edges in graph.edges.values())
        graph.metadata["num_modules"] = len(set(n.node_id for n in graph.nodes["file"]))

        return graph

    @staticmethod
    def run_incremental(
        old_graph: GraphData,
        old_modules: list[ParsedModule],
        new_modules: list[ParsedModule],
    ) -> GraphData:
        """Convenience: auto-compute delta and apply."""
        old_module_map = {m.relative_path: m for m in old_modules}
        new_module_map = {m.relative_path: m for m in new_modules}

        added = [m for m in new_modules if m.relative_path not in old_module_map]
        updated = [
            m for m in new_modules
            if m.relative_path in old_module_map
            and old_module_map[m.relative_path].content != m.content
        ]
        removed = [path for path in old_module_map if path not in new_module_map]

        delta = GraphDelta(
            added=tuple(added),
            updated=tuple(updated),
            removed=tuple(removed),
        )
        return GraphUpdater().run(old_graph, delta)

    def _remove_changed_content(self, graph: GraphData, changed_file_ids: set[str]) -> None:
        """Remove nodes and edges for changed files."""
        graph.nodes["file"] = [
            n for n in graph.nodes["file"] if n.node_id not in changed_file_ids
        ]

        for node_type in ("function", "class", "statement"):
            graph.nodes[node_type] = [
                n for n in graph.nodes[node_type]
                if not any(n.node_id.startswith(f"{file_id}::") for file_id in changed_file_ids)
            ]

        for edge_type in graph.edges:
            graph.edges[edge_type] = [
                e for e in graph.edges[edge_type]
                if not self._edge_involves_changed_file(e, changed_file_ids)
            ]

    @staticmethod
    def _edge_involves_changed_file(edge: Any, changed_file_ids: set[str]) -> bool:
        """Check if edge source is in changed files."""
        return edge.source_id.split("::")[0] in changed_file_ids

    def _deduplicate_file_nodes(self, graph: GraphData) -> None:
        """Remove duplicate file nodes, keep one with more content."""
        seen = {}
        deduplicated = []

        for node in graph.nodes["file"]:
            if node.node_id not in seen:
                seen[node.node_id] = node
                deduplicated.append(node)
            else:
                existing_len = seen[node.node_id].attributes.get("content_length", 0)
                new_len = node.attributes.get("content_length", 0)
                if new_len > existing_len:
                    deduplicated.remove(seen[node.node_id])
                    deduplicated.append(node)
                    seen[node.node_id] = node

        graph.nodes["file"] = deduplicated

    @staticmethod
    def _merge_graphs(target: GraphData, source: GraphData) -> None:
        """Merge source into target in-place."""
        for node_type in target.nodes:
            target.nodes[node_type].extend(source.nodes[node_type])
        for edge_type in target.edges:
            target.edges[edge_type].extend(source.edges[edge_type])


__all__ = ["GraphDelta", "GraphUpdater"]
