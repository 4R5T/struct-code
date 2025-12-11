"""Build repository graphs from parsed AST modules."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from struct_code.graph.parser import ParsedModule, ParseOutput

# ============================================================================
# Graph Data Structures
# ============================================================================


@dataclass(frozen=True)
class GraphNode:
    """Represents a node in the repository graph."""

    node_id: str
    node_type: str  # "file", "function", "class", "statement"
    name: str | None = None
    attributes: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class GraphEdge:
    """Represents an edge (relationship) in the repository graph."""

    source_id: str
    target_id: str
    relation_type: str  # "imports", "calls", "defines", "inherits", "contains"
    attributes: dict[str, Any] = field(default_factory=dict)


@dataclass
class GraphData:
    """Complete graph representation of a repository.

    Contains nodes indexed by type, edges grouped by relationship type,
    and metadata about the graph.
    """

    # Nodes by type
    nodes: dict[str, list[GraphNode]] = field(
        default_factory=lambda: {
            "file": [],
            "function": [],
            "class": [],
            "statement": [],
        }
    )

    # Edges by relationship type
    edges: dict[str, list[GraphEdge]] = field(
        default_factory=lambda: {
            "imports": [],
            "calls": [],
            "defines": [],
            "inherits": [],
            "contains": [],
        }
    )

    # Metadata
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary format for serialization."""
        return {
            "nodes": {
                node_type: [
                    {
                        "id": node.node_id,
                        "name": node.name,
                        "type": node.node_type,
                        "attributes": node.attributes,
                    }
                    for node in nodes
                ]
                for node_type, nodes in self.nodes.items()
            },
            "edges": {
                edge_type: [
                    {
                        "source": edge.source_id,
                        "target": edge.target_id,
                        "relation": edge.relation_type,
                        "attributes": edge.attributes,
                    }
                    for edge in edges
                ]
                for edge_type, edges in self.edges.items()
            },
            "metadata": self.metadata,
        }


# ============================================================================
# Graph Builder
# ============================================================================


class GraphBuilder:
    """Assemble repository graphs from parsed modules.

    This builder converts the output of RepoParser into a heterogeneous graph
    with nodes (files, functions, classes, statements) and edges (imports,
    calls, definitions, inheritance, containment).
    """

    def __init__(self, relation_whitelist: Sequence[str] | None = None) -> None:
        """Initialize the builder.

        Args:
          relation_whitelist: If specified, only include these relation types.
                             Example: ["imports", "calls", "defines"]
        """
        self._relation_whitelist = set(relation_whitelist or ())

    def run(self, parse_output: ParseOutput) -> GraphData:
        """Build a complete graph from parsed output.

        Args:
          parse_output: ParseOutput from RepoParser.

        Returns:
          GraphData with nodes and edges.
        """
        return self.build_from_modules(parse_output.modules)

    def build_from_modules(self, modules: Iterable[ParsedModule]) -> GraphData:
        """Construct a graph from parsed modules.

        Args:
          modules: Iterable of ParsedModule objects.

        Returns:
          GraphData with all nodes and edges extracted.
        """
        graph = GraphData()
        modules_list = list(modules)

        # Build a mapping of module paths for cross-file reference resolution
        module_map = {m.relative_path: m for m in modules_list}

        # Step 1: Add all file nodes
        self._add_file_nodes(graph, modules_list)

        # Step 2: Add AST nodes (functions, classes, statements)
        self._add_ast_nodes(graph, modules_list)

        # Step 3: Add definition edges (file defines function/class)
        self._add_definition_edges(graph, modules_list)

        # Step 4: Add containment edges (function contains statement)
        self._add_containment_edges(graph, modules_list)

        # Step 5: Add import edges (file imports file)
        self._add_import_edges(graph, modules_list, module_map)

        # Step 6: Add call edges (function calls function)
        self._add_call_edges(graph, modules_list)

        # Step 7: Add inheritance edges (class inherits class)
        self._add_inheritance_edges(graph, modules_list)

        # Set metadata
        graph.metadata = {
            "num_modules": len(modules_list),
            "num_nodes": sum(len(nodes) for nodes in graph.nodes.values()),
            "num_edges": sum(len(edges) for edges in graph.edges.values()),
        }

        return graph

    def _add_file_nodes(self, graph: GraphData, modules: list[ParsedModule]) -> None:
        """Add file nodes to the graph."""
        for module in modules:
            node = GraphNode(
                node_id=module.relative_path,
                node_type="file",
                name=Path(module.relative_path).name,
                attributes={
                    "relative_path": module.relative_path,
                    "file_path": module.file_path,
                    "content_length": len(module.content),
                },
            )
            graph.nodes["file"].append(node)

    def _add_ast_nodes(self, graph: GraphData, modules: list[ParsedModule]) -> None:
        """Add function, class, and statement nodes to the graph."""
        for module in modules:
            for ast_node in module.nodes:
                attrs = ast_node.attributes or {}
                graph_node = GraphNode(
                    node_id=ast_node.node_id,
                    node_type=ast_node.node_type,
                    name=ast_node.name,
                    attributes={
                        "start_line": ast_node.start_line,
                        "end_line": ast_node.end_line,
                        **attrs,
                    },
                )
                if ast_node.node_type in graph.nodes:
                    graph.nodes[ast_node.node_type].append(graph_node)

    def _add_definition_edges(
        self, graph: GraphData, modules: list[ParsedModule]
    ) -> None:
        """Add edges from file to functions/classes it defines."""
        for module in modules:
            file_id = module.relative_path

            for ast_node in module.nodes:
                # Only functions and classes at module level (top-level)
                if ast_node.node_type in ("function", "class"):
                    # Top-level: node_id format is "file.py::name"  (one ::)
                    # Nested: node_id format is "file.py::Class::method" (two or more ::)
                    is_top_level = ast_node.node_id.count("::") == 1
                    if is_top_level:
                        if self._should_include_relation("defines"):
                            edge = GraphEdge(
                                source_id=file_id,
                                target_id=ast_node.node_id,
                                relation_type="defines",
                                attributes={"node_type": ast_node.node_type},
                            )
                            graph.edges["defines"].append(edge)

    def _add_containment_edges(
        self, graph: GraphData, modules: list[ParsedModule]
    ) -> None:
        """Add edges from parent scope to contained statements."""
        for module in modules:
            for ast_node in module.nodes:
                if ast_node.node_type == "statement":
                    # Extract parent from node_id: "file.py::Class::method::if_10" -> "file.py::Class::method"
                    parts = ast_node.node_id.split("::")
                    if len(parts) > 1:
                        parent_id = "::".join(parts[:-1])
                        if self._should_include_relation("contains"):
                            edge = GraphEdge(
                                source_id=parent_id,
                                target_id=ast_node.node_id,
                                relation_type="contains",
                                attributes={"statement_type": ast_node.name},
                            )
                            graph.edges["contains"].append(edge)

    def _add_import_edges(
        self,
        graph: GraphData,
        modules: list[ParsedModule],
        module_map: dict[str, ParsedModule],
    ) -> None:
        """Add edges for module imports."""
        if not self._should_include_relation("imports"):
            return

        for module in modules:
            file_id = module.relative_path

            for imp in module.imports:
                # Resolve imported module name to relative path
                target_file_id = self._resolve_import(
                    imp.module_name, file_id, module_map
                )

                if target_file_id and target_file_id in module_map:
                    edge = GraphEdge(
                        source_id=file_id,
                        target_id=target_file_id,
                        relation_type="imports",
                        attributes={
                            "module_name": imp.module_name,
                            "imported_names": list(imp.imported_names),
                            "is_from": imp.is_from,
                        },
                    )
                    graph.edges["imports"].append(edge)

    def _add_call_edges(self, graph: GraphData, modules: list[ParsedModule]) -> None:
        """Add edges for function calls."""
        if not self._should_include_relation("calls"):
            return

        for module in modules:
            for call in module.calls:
                # Build a map of available symbols in this module
                available_symbols = {}
                for ast_node in module.nodes:
                    if ast_node.node_type in ("function", "class"):
                        available_symbols[ast_node.name] = ast_node.node_id

                # Try to resolve the callee
                if call.callee_name in available_symbols:
                    target_id = available_symbols[call.callee_name]

                    edge = GraphEdge(
                        source_id=call.caller_id,
                        target_id=target_id,
                        relation_type="calls",
                        attributes={"callee_name": call.callee_name},
                    )
                    graph.edges["calls"].append(edge)

    def _add_inheritance_edges(
        self, graph: GraphData, modules: list[ParsedModule]
    ) -> None:
        """Add edges for class inheritance."""
        if not self._should_include_relation("inherits"):
            return

        # Build a map of class names to IDs across all modules
        class_map = {}
        for module in modules:
            for ast_node in module.nodes:
                if ast_node.node_type == "class":
                    class_map[ast_node.name] = ast_node.node_id

        for module in modules:
            for inheritance in module.inheritance:
                # Resolve parent class ID
                if (
                    inheritance.parent_class_name in class_map
                    and inheritance.child_class_name in class_map
                ):
                    child_id = class_map[inheritance.child_class_name]
                    parent_id = class_map[inheritance.parent_class_name]

                    edge = GraphEdge(
                        source_id=child_id,
                        target_id=parent_id,
                        relation_type="inherits",
                        attributes={"parent_class_name": inheritance.parent_class_name},
                    )
                    graph.edges["inherits"].append(edge)

    def _resolve_import(
        self, module_name: str, from_file: str, module_map: dict[str, ParsedModule]
    ) -> str | None:
        """Resolve an import statement to a file ID.

        Args:
          module_name: Name of the imported module (e.g., "os.path", "my_package.utils")
          from_file: The file doing the importing
          module_map: Mapping of file IDs to ParsedModule objects

        Returns:
          The file ID of the imported module, or None if not found.
        """
        # Direct match: "from os.path import X" -> look for os/path.py
        parts = module_name.split(".")

        # Try variations
        candidates = [
            "/".join(parts) + ".py",  # os/path.py
            "/".join(parts) + "/__init__.py",  # os/path/__init__.py
        ]

        # Also try relative to the importing file's directory
        from_dir = str(Path(from_file).parent)

        for candidate in candidates:
            full_path = f"{from_dir}/{candidate}" if from_dir != "." else candidate
            # Normalize path separators
            full_path = full_path.replace("./", "")

            if full_path in module_map:
                return full_path

            # Try without directory prefix
            if candidate in module_map:
                return candidate

        return None

    def _should_include_relation(self, relation_type: str) -> bool:
        """Check if a relation type should be included based on whitelist."""
        if not self._relation_whitelist:
            return True
        return relation_type in self._relation_whitelist


__all__ = [
    "GraphNode",
    "GraphEdge",
    "GraphData",
    "GraphBuilder",
]
