import ast
import difflib
import logging
from typing import Any

from struct_code.graph.parser import PythonASTExtractor, RepoParser

logger = logging.getLogger(__name__)


class Scorer:
    def score(
        self, generated_code: str, ground_truth_code: str, context: dict[str, Any]
    ) -> dict[str, float]:
        """
        Compute scores for generated code.
        Returns:
            {
                "struct_bleu": 0.0 to 1.0 (advanced structural match),
                "similarity": 0.0 to 1.0 (text match),
                "graph_similarity": 0.0 to 1.0 (call graph match),
                "overall": weighted average
            }
        """
        struct_bleu = self._compute_struct_bleu(generated_code, ground_truth_code)
        similarity = self._compute_similarity(generated_code, ground_truth_code)
        graph_sim = self._compute_graph_similarity(generated_code, ground_truth_code)

        return {
            "struct_bleu": struct_bleu,
            "similarity": similarity,
            "graph_similarity": graph_sim,
            "overall": (struct_bleu * 0.4 + similarity * 0.2 + graph_sim * 0.4),
        }

    def _compute_similarity(self, gen: str, truth: str) -> float:
        """
        Compute text similarity ratio.
        """
        return difflib.SequenceMatcher(None, gen, truth).ratio()

    def _compute_graph_similarity(self, gen: str, truth: str) -> float:
        """
        Compute structural similarity based on outgoing function calls.
        Uses Jaccard similarity of the set of callees.
        """
        def get_callees(code: str, name: str) -> set[str]:
            try:
                tree = ast.parse(code)
                extractor = PythonASTExtractor(file_path=name, relative_path=name)
                extractor.visit(tree)
                return {call.callee_name for call in extractor.calls}
            except IndentationError:
                # Defensive: try dedenting if code has indentation
                try:
                    import textwrap
                    dedented = textwrap.dedent(code)
                    tree = ast.parse(dedented)
                    extractor = PythonASTExtractor(file_path=name, relative_path=name)
                    extractor.visit(tree)
                    return {call.callee_name for call in extractor.calls}
                except Exception as e:
                    logger.warning(f"Failed to extract callees from {name} (after dedent): {e}")
                    return set()
            except Exception as e:
                logger.warning(f"Failed to extract callees from {name}: {e}")
                return set()

        gen_callees = get_callees(gen, "generated.py")
        truth_callees = get_callees(truth, "truth.py")

        if not gen_callees and not truth_callees:
            return 1.0

        union = gen_callees | truth_callees
        if not union:
            return 0.0

        intersection = gen_callees & truth_callees
        return len(intersection) / len(union)

    def _compute_struct_bleu(self, gen: str, truth: str) -> float:
        """
        Compute comprehensive structural similarity (StructBLEU).
        Components:
        1. Data Flow (Variable usage: Load/Store)
        2. Control Flow (Statement types and nesting)
        3. API Usage (Imports)
        4. Topology (Calls - redundant with graph_sim but included for completeness in BLEU)
        """
        def extract_features(code: str, name: str) -> dict[str, set[Any]]:
            try:
                # Normalize indentation to handle code extracted from class methods
                import textwrap
                normalized_code = textwrap.dedent(code)

                # Use RepoParser logic to get full ParsedModule
                parsed = RepoParser.parse_single_file(name, name, normalized_code)
                if parsed.parse_errors:
                    logger.debug(f"Parse errors in {name}: {parsed.parse_errors}")
                    return {}

                # 1. Data Flow: (scope_suffix, var_name, ctx)
                data_flow = set()
                for df in parsed.data_flow:
                    # simplistic scope normalization
                    scope_suffix = df.scope_id.split("::")[-1] if df.scope_id else ""
                    data_flow.add((scope_suffix, df.variable_name, df.ctx_type))

                # 2. Control Flow: (scope_suffix, stmt_type)
                control_flow = set()
                for node in parsed.nodes:
                    if node.node_type == "statement":
                         # Extract scope from node_id
                         # ID format: path::scope::stmt_line
                         parts = node.node_id.split("::")
                         if len(parts) >= 2:
                             scope_suffix = parts[-2]
                             control_flow.add((scope_suffix, node.name))

                # 3. API Usage: (module, names)
                imports = set()
                for imp in parsed.imports:
                    imports.add((imp.module_name, imp.imported_names))

                # 4. Topology: (callee_name)
                calls = set()
                for call in parsed.calls:
                    calls.add(call.callee_name)

                return {
                    "data_flow": data_flow,
                    "control_flow": control_flow,
                    "imports": imports,
                    "calls": calls
                }
            except Exception as e:
                logger.warning(f"Failed to extract features from {name}: {e}")
                return {}

        feats_gen = extract_features(gen, "generated.py")
        feats_truth = extract_features(truth, "truth.py")

        if not feats_gen and not feats_truth:
            return 0.0 # Failed parsing both usually means empty or error

        scores = []
        for key in ["data_flow", "control_flow", "imports", "calls"]:
            s1 = feats_gen.get(key, set())
            s2 = feats_truth.get(key, set())

            if not s1 and not s2:
                scores.append(1.0)
                continue

            union = s1 | s2
            inter = s1 & s2
            if not union:
                scores.append(0.0)
            else:
                scores.append(len(inter) / len(union))

        return sum(scores) / len(scores)
