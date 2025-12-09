from pathlib import Path
from typing import Any


class SimilarityScorer:
    """Calculates similarity between two classes based on multiple heuristics."""

    def __init__(
        self,
        func_nodes: dict[str, Any],
        class_methods: dict[str, dict[str, str]],
        class_call_graph: dict[str, dict[str, set[str]]],
        class_parents: dict[str, set[str]],
        module_imports: dict[str, set[str]],
    ):
        self.func_nodes = func_nodes
        self.class_methods = class_methods
        self.class_call_graph = class_call_graph
        self.class_parents = class_parents
        self.module_imports = module_imports

    def score(self, c1: str, c2: str) -> float:
        """Compute aggregate similarity score [0.0, 1.0]."""
        method_score = self._method_signature_score(c1, c2)
        call_score = self._call_shape_score(c1, c2)
        inherit_score = self._inherit_score(c1, c2)
        imports_score = self._imports_score(c1, c2)
        path_score = self._path_score(c1, c2)

        return (
            0.3 * method_score
            + 0.25 * call_score
            + 0.15 * inherit_score
            + 0.2 * imports_score
            + 0.1 * path_score
        )

    def _split_node_id(self, node_id: str) -> tuple[str, list[str], str]:
        """Return (file, owner_scopes, func_name/class_name)."""
        parts = node_id.split("::")
        file_id = parts[0]
        name = parts[-1] if len(parts) > 1 else parts[0]
        owners = parts[1:-1] if len(parts) > 2 else []
        return file_id, owners, name

    def _method_signature_score(self, c1: str, c2: str) -> float:
        m1 = self.class_methods.get(c1, {})
        m2 = self.class_methods.get(c2, {})
        if not m1 or not m2:
            return 0.0
        names1, names2 = set(m1), set(m2)
        inter = names1 & names2
        union = names1 | names2
        name_jaccard = len(inter) / len(union) if union else 0.0

        # Argument/async similarity on overlapping names
        arg_scores = []
        for name in inter:
            f1 = self.func_nodes[m1[name]]
            f2 = self.func_nodes[m2[name]]
            n1 = f1.attributes.get("num_args", 0)
            n2 = f2.attributes.get("num_args", 0)
            arg_sim = 1 - abs(n1 - n2) / max(n1, n2, 1)
            async_match = (
                1.0 if f1.attributes.get("async") == f2.attributes.get("async") else 0.8
            )
            arg_scores.append(0.8 * arg_sim + 0.2 * async_match)

        arg_score = sum(arg_scores) / len(arg_scores) if arg_scores else 0.0
        size_penalty = 1 - abs(len(names1) - len(names2)) / max(
            len(names1), len(names2)
        )

        return 0.5 * name_jaccard + 0.3 * arg_score + 0.2 * size_penalty

    def _call_shape_score(self, c1: str, c2: str) -> float:
        cg1 = self.class_call_graph.get(c1, {})
        cg2 = self.class_call_graph.get(c2, {})
        edges1: set[tuple[str, str]] = set()
        edges2: set[tuple[str, str]] = set()

        for caller, callees in cg1.items():
            caller_name = self.func_nodes[caller].name
            for callee in callees:
                edges1.add((caller_name, self.func_nodes[callee].name))

        for caller, callees in cg2.items():
            caller_name = self.func_nodes[caller].name
            for callee in callees:
                edges2.add((caller_name, self.func_nodes[callee].name))

        if not edges1 or not edges2:
            return 0.0

        inter = edges1 & edges2
        union = edges1 | edges2
        jaccard = len(inter) / len(union) if union else 0.0
        has_chain_overlap = 0.1 if inter else 0.0

        return jaccard + has_chain_overlap

    def _inherit_score(self, c1: str, c2: str) -> float:
        p1 = self.class_parents.get(c1, set())
        p2 = self.class_parents.get(c2, set())
        if not p1 or not p2:
            return 0.0
        overlap = len(p1 & p2)
        union = len(p1 | p2) or 1
        return overlap / union

    def _imports_score(self, c1: str, c2: str) -> float:
        f1, _, _ = self._split_node_id(c1)
        f2, _, _ = self._split_node_id(c2)
        imp1 = self.module_imports.get(f1, set())
        imp2 = self.module_imports.get(f2, set())
        union = imp1 | imp2
        if not union:
            return 0.0
        return len(imp1 & imp2) / len(union)

    def _path_score(self, c1: str, c2: str) -> float:
        f1, _, _ = self._split_node_id(c1)
        f2, _, _ = self._split_node_id(c2)
        p1 = Path(f1).parent
        p2 = Path(f2).parent
        if p1 == p2:
            return 1.0
        if p1.parent == p2.parent:
            return 0.5
        return 0.0
