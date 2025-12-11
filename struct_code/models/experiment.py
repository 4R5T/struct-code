import json
import logging
import textwrap
from pathlib import Path
from typing import Any

from struct_code.graph.builder import GraphBuilder, GraphData
from struct_code.graph.graph import RepoGraph, format_subgraph_text
from struct_code.graph.loader import RepoLoader
from struct_code.graph.parser import ParseOutput, RepoParser
from struct_code.models.similarity import SimilarityScorer
from struct_code.utils.llm import ExperimentLLMClient, LocalUnslothCaller, RemoteCaller
from struct_code.utils.score import Scorer

logger = logging.getLogger(__name__)


class ExperimentRunner:
    def __init__(self, output_dir: str = "experiment_output"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.scorer = Scorer()

    def run(
        self,
        repo_url: str,
        model_name: str = "gpt-4o-mini",
        provider: str = "openai",
        api_key: str | None = None,
        base_url: str | None = None,
        limit: int = 5,
    ):
        """
        Full pipeline:
        1. Setup LLM (Remote or Local)
        2. Load/Clone Repo
        3. Mine Subgraphs
        4. Run Generation & Scoring
        5. Save Results
        """
        logger.info(f"Starting experiment on {repo_url} with model {model_name} ({provider})")

        # Setup LLM Backend
        if provider == "local":
            caller = LocalUnslothCaller(model_name=model_name)
        elif provider in ["openai", "anthropic", "gemini", "xai", "deepseek"]:
            caller = RemoteCaller(
                provider=provider,
                model_name=model_name,
                api_key=api_key,
                base_url=base_url
            )
        else:
            raise ValueError(f"Unknown provider: {provider}. Use 'local' or one of {list(RemoteCaller.PROVIDERS.keys())}")

        self.client = ExperimentLLMClient(caller=caller)

        # 1. Load Repo (prefer git, enforce repo roots)
        loader = RepoLoader(include_globs=["**/*.py"])
        parser = RepoParser()
        builder = GraphBuilder()

        if repo_url.startswith("http") or repo_url.startswith("git@"):
            logger.info("Cloning repository...")
            snapshot = loader.run_from_git(repo_url, branch="main")
        else:
            # Assume local path
            path = Path(repo_url)
            if not path.exists():
                raise FileNotFoundError(f"Repo not found: {repo_url}")
            if not (path / ".git").exists():
                raise ValueError(f"Local path is not a git repository: {repo_url}")
            snapshot = loader.run(path)

        parse_output = parser.run(snapshot)
        graph = builder.run(parse_output)
        repo_graph = RepoGraph(graph)

        # 2. Mine Candidates
        logger.info("Mining candidates...")
        candidates = self._mine_candidates(graph, parse_output)

        cand_path = self.output_dir / "candidates.json"
        with open(cand_path, "w") as f:
            json.dump(candidates, f, indent=2)
        logger.info(f"Saved {len(candidates)} candidates to {cand_path}")

        # 3. Run Evaluation
        logger.info(f"Running evaluation on top {limit} candidates...")
        results = self._evaluate_candidates(candidates, repo_graph, limit=limit)

        res_path = self.output_dir / "results.json"
        with open(res_path, "w") as f:
            json.dump(results, f, indent=2)
        logger.info(f"Saved results to {res_path}")

    def _mine_candidates(
        self,
        graph: GraphData,
        parse_output: ParseOutput,
    ) -> list[dict[str, Any]]:
        """Mine ABC / A'B'C' pairs from similar classes."""
        modules = parse_output.modules

        # Index nodes
        func_nodes: dict[str, Any] = {}
        class_nodes: dict[str, Any] = {}
        module_by_path: dict[str, Any] = {}
        for mod in modules:
            module_by_path[mod.relative_path] = mod
            for node in mod.nodes:
                if node.node_type == "function":
                    func_nodes[node.node_id] = node
                elif node.node_type == "class":
                    class_nodes[node.node_id] = node

        def _split_node_id(node_id: str) -> tuple[str, list[str], str]:
            """Return (file, owner_scopes, func_name/class_name)."""
            parts = node_id.split("::")
            file_id = parts[0]
            name = parts[-1] if len(parts) > 1 else parts[0]
            owners = parts[1:-1] if len(parts) > 2 else []
            return file_id, owners, name

        def _extract_code(node_id: str) -> str:
            """Slice source using node span; normalize indentation."""
            func_node = func_nodes.get(node_id)
            if not func_node:
                return ""
            file_id = node_id.split("::")[0]
            mod = module_by_path.get(file_id)
            if not mod:
                return ""
            lines = mod.content.splitlines()
            raw_code = "\n".join(lines[func_node.start_line - 1 : func_node.end_line])
            # Remove leading whitespace from class methods to make code parseable
            return textwrap.dedent(raw_code)

        def _func_payload(node_id: str) -> dict[str, Any] | None:
            func_node = func_nodes.get(node_id)
            if not func_node:
                return None
            file_id, owners, func_name = _split_node_id(node_id)
            owner = "::".join(owners)
            return {
                "code": _extract_code(node_id),
                "doc": "",
                "file": file_id,
                "owner": owner,
                "name": func_name,
                "id": node_id,
            }

        # Build class -> methods map
        class_methods: dict[str, dict[str, str]] = {}
        for class_id in class_nodes:
            prefix = f"{class_id}::"
            methods: dict[str, str] = {}
            for func_id, func_node in func_nodes.items():
                if func_id.startswith(prefix):
                    methods[func_node.name] = func_id
            if methods:
                class_methods[class_id] = methods

        # Build per-class call graph (only intra-class method calls)
        class_call_graph: dict[str, dict[str, set[str]]] = {}
        debug_calls_log_count = 0

        # Log some class IDs to verify format
        logger.info(f"Total class nodes: {len(class_nodes)}")
        for cid in list(class_nodes.keys())[:3]:
            logger.info(f"Class ID example: {cid}")

        for mod in modules:
            for call in mod.calls:
                caller_id = call.caller_id

                # Debug: Check if caller looks like a method (has at least 2 separators, file::class::method)
                if debug_calls_log_count < 5 and caller_id.count("::") >= 2:
                    logger.info(f"DEBUG METHOD CALL: caller={caller_id}, callee={call.callee_name}")
                    debug_calls_log_count += 1

                # Find enclosing class
                owner_class = None
                for class_id in class_nodes:
                    if caller_id.startswith(f"{class_id}::"):
                        owner_class = class_id
                        break

                if not owner_class:
                    continue

                methods = class_methods.get(owner_class, {})
                if caller_id not in methods.values():
                    continue

                callee_id = methods.get(call.callee_name)
                if not callee_id:
                    # Logic failure point?
                    # logger.info(f"Skipping call {call.callee_name} in {owner_class} (not in methods)")
                    continue

                # If we get here, we found a valid link
                # logger.info(f"FOUND LINK: {caller_id} -> {callee_id}")

                call_graph = class_call_graph.setdefault(owner_class, {})
                call_graph.setdefault(caller_id, set()).add(callee_id)

        # Precompute chains for ALL classes
        class_chains: dict[str, list[tuple[str, str, str | None]]] = {}
        total_3hop = 0

        for class_id, call_graph in class_call_graph.items():
            chains = []
            # Strategy: Find A->B->C
            for A, targets_B in call_graph.items():
                for B in targets_B:
                    if B not in call_graph:
                        continue

                    for C in call_graph[B]:
                        if len({A, B, C}) < 3:
                            continue
                        chains.append((A, B, C))
                        total_3hop += 1

            if chains:
                class_chains[class_id] = chains

        logger.info(f"Chain stats: 3-hop={total_3hop}")

        # Precompute module-level imports for similarity
        module_imports: dict[str, set[str]] = {}
        for mod in modules:
            imports = {imp.module_name for imp in mod.imports}
            module_imports[mod.relative_path] = imports

        # Build inheritance map (child -> parents)
        class_parents: dict[str, set[str]] = {}
        for edge in graph.edges.get("inherits", []):
            class_parents.setdefault(edge.source_id, set()).add(edge.target_id)

        # --- Refactored Similarity Logic ---
        similarity_scorer = SimilarityScorer(
            func_nodes=func_nodes,
            class_methods=class_methods,
            class_call_graph=class_call_graph,
            class_parents=class_parents,
            module_imports=module_imports,
        )

        class_ids = list(class_methods)
        similar_pairs: list[tuple[str, str, float]] = []
        for i in range(len(class_ids)):
            for j in range(i + 1, len(class_ids)):
                c1, c2 = class_ids[i], class_ids[j]
                score = similarity_scorer.score(c1, c2)
                if score >= 0.3:
                    similar_pairs.append((c1, c2, score))

        logger.info(f"Found {len(similar_pairs)} similar class pairs (>=0.3)")

        def _get_node_features(node_id: str) -> list[float]:
            node = func_nodes.get(node_id)
            if not node:
                return [0, 0]
            # [num_args, is_async]
            return [
                float(node.attributes.get("num_args", 0)),
                1.0 if node.attributes.get("async") else 0.0
            ]

        def _chain_similarity(chain1, chain2) -> float:
            # chain: (A, B, C)
            # Compare A vs A', B vs B', C vs C'
            score = 0.0
            for k in range(3):
                f1 = _get_node_features(chain1[k])
                f2 = _get_node_features(chain2[k])

                # Arg count similarity: 1 - |d| / max
                n1, n2 = f1[0], f2[0]
                arg_sim = 1.0 - abs(n1 - n2) / max(n1, n2, 1)

                # Async match
                async_match = 1.0 if f1[1] == f2[1] else 0.0

                score += 0.8 * arg_sim + 0.2 * async_match

            return score / 3.0

        # Build candidates: chains that have STRUCTURALLY similar peer chains
        candidates: list[dict[str, Any]] = []
        for c1, c2, score in sorted(similar_pairs, key=lambda x: x[2], reverse=True):
            chains1 = class_chains.get(c1, [])
            chains2 = class_chains.get(c2, [])

            if not chains1 or not chains2:
                continue

            for ch1 in chains1:
                best_match = None
                best_score = -1.0

                # Find best matching chain in peer class
                for ch2 in chains2:
                    sim = _chain_similarity(ch1, ch2)
                    if sim > best_score:
                        best_score = sim
                        best_match = ch2

                # Threshold for structural similarity
                if best_score < 0.8:
                    continue

                A, B, C = ch1
                A2, B2, C2 = best_match

                # Prepare payloads with new terminology
                payload_caller = _func_payload(A)
                payload_target = _func_payload(B)
                payload_callee = _func_payload(C)
                
                payload_peer_caller = _func_payload(A2)
                payload_peer_target = _func_payload(B2)
                payload_peer_callee = _func_payload(C2)

                if not all([payload_caller, payload_target, payload_callee, 
                           payload_peer_caller, payload_peer_target, payload_peer_callee]):
                    continue
                if len(payload_target["code"].splitlines()) <= 2:
                    continue
                if len(payload_peer_target["code"].splitlines()) <= 2:
                    continue

                candidates.append(
                    {
                        "caller": payload_caller,
                        "target": payload_target,
                        "callee": payload_callee,
                        "peer": {
                            "caller": payload_peer_caller, 
                            "target": payload_peer_target, 
                            "callee": payload_peer_callee
                        },
                        "class_pair": {"primary": c1, "peer": c2},
                        "similarity": score, # Class similarity
                        "chain_similarity": best_score
                    }
                )

        return candidates

    def _evaluate_candidates(
        self,
        candidates: list[dict[str, Any]],
        repo_graph: RepoGraph,
        limit: int = 5,
    ) -> list[dict[str, Any]]:
        # Logic from run_experiment.py
        results = []
        subset = sorted(
            candidates,
            key=lambda x: x.get("similarity", 0.0),
            reverse=True,
        )[:limit]  # top-N similar pairs

        for idx, item in enumerate(subset):
            peer = item.get("peer")
            # Build context with new key names matching experiment.yaml
            context_simple = {
                "name_target": item["target"]["name"],
                "name_caller": item["caller"]["name"],
                "name_callee": item["callee"]["name"],
                "code_caller": item["caller"]["code"],
                "code_callee": item["callee"]["code"],
            }

            # Extract small graph contexts (unused in current prompt but kept for logic)
            graph_context_target = ""
            graph_context_peer_target = ""
            try:
                subgraph_target = repo_graph.extract_subgraph(
                    item["target"]["id"],
                    max_depth=2,
                    relation_whitelist=("calls", "imports"),
                    node_types=("file", "function"),
                )
                graph_context_target = format_subgraph_text(subgraph_target)
                if peer:
                    subgraph_peer_target = repo_graph.extract_subgraph(
                        peer["target"]["id"],
                        max_depth=2,
                        relation_whitelist=("calls", "imports"),
                        node_types=("file", "function"),
                    )
                    graph_context_peer_target = format_subgraph_text(subgraph_peer_target)
            except Exception as e:
                logger.warning(f"Failed to build graph context: {e}")

            # Simple Generation
            try:
                gen_simple = self.client.generate_function(
                    "generation_simple", context_simple
                )
                score_simple = (
                    self.scorer.score(
                        gen_simple,
                        item["target"]["code"],
                        {"target_name": item["target"]["name"]},
                    )
                    if gen_simple
                    else {"error": "Empty"}
                )
            except Exception as e:
                score_simple = {"error": str(e)}
                gen_simple = ""

            # Augmented Generation
            try:
                if peer:
                    context_aug = {
                        **context_simple,
                        "name_peer_caller": peer["caller"]["name"],
                        "code_peer_caller": peer["caller"]["code"],
                        "name_peer_target": peer["target"]["name"],
                        "code_peer_target": peer["target"]["code"],
                        "name_peer_callee": peer["callee"]["name"],
                        "code_peer_callee": peer["callee"]["code"],
                        # "graph_target": graph_context_target,
                        # "graph_peer_target": graph_context_peer_target,
                    }
                    gen_aug = self.client.generate_function(
                        "generation_augmented", context_aug
                    )
                    score_aug = (
                        self.scorer.score(
                            gen_aug,
                            item["target"]["code"],
                            {"target_name": item["target"]["name"]},
                        )
                        if gen_aug
                        else {"error": "Empty"}
                    )
                else:
                    gen_aug = ""
                    score_aug = {"skipped": "No peer chain"}
            except Exception as e:
                score_aug = {"error": str(e)}
                gen_aug = ""

            results.append(
                {
                    "id": idx,
                    "target": item["target"]["name"],
                    "simple": {"code": gen_simple, "score": score_simple},
                    "augmented": {"code": gen_aug, "score": score_aug},
                }
            )

        return results

        # Logic from run_experiment.py
        results = []
        subset = sorted(
            candidates,
            key=lambda x: x.get("similarity", 0.0),
            reverse=True,
        )[:limit]  # top-N similar pairs

        for idx, item in enumerate(subset):
            peer = item.get("peer")
            context_simple = {
                "name_B": item["B"]["name"],
                "name_A": item["A"]["name"],
                "name_C": item["C"]["name"],
                "code_A": item["A"]["code"],
                "code_C": item["C"]["code"],
            }

            # Extract small graph contexts (calls + imports) for B and B'
            graph_context_B = ""
            graph_context_B_prime = ""
            try:
                subgraph_B = repo_graph.extract_subgraph(
                    item["B"]["id"],
                    max_depth=2,
                    relation_whitelist=("calls", "imports"),
                    node_types=("file", "function"),
                )
                graph_context_B = format_subgraph_text(subgraph_B)
                if peer:
                    subgraph_Bp = repo_graph.extract_subgraph(
                        peer["B"]["id"],
                        max_depth=2,
                        relation_whitelist=("calls", "imports"),
                        node_types=("file", "function"),
                    )
                    graph_context_B_prime = format_subgraph_text(subgraph_Bp)
            except Exception as e:
                logger.warning(f"Failed to build graph context: {e}")

            # Simple Generation
            try:
                gen_simple = self.client.generate_function(
                    "generation_simple", context_simple
                )
                score_simple = (
                    self.scorer.score(
                        gen_simple,
                        item["B"]["code"],
                        {"target_name": item["B"]["name"]},
                    )
                    if gen_simple
                    else {"error": "Empty"}
                )
            except Exception as e:
                score_simple = {"error": str(e)}
                gen_simple = ""

            # Augmented Generation
            try:
                if peer:
                    context_aug = {
                        **context_simple,
                        "name_B_prime": peer["B"]["name"],
                        "name_A_prime": peer["A"]["name"],
                        "name_C_prime": peer["C"]["name"],
                        "code_B_prime": peer["B"]["code"],
                        "code_A_prime": peer["A"]["code"],
                        "code_C_prime": peer["C"]["code"],
                        "graph_B": graph_context_B,
                        "graph_B_prime": graph_context_B_prime,
                    }
                    gen_aug = self.client.generate_function(
                        "generation_augmented", context_aug
                    )
                    score_aug = (
                        self.scorer.score(
                            gen_aug,
                            item["B"]["code"],
                            {"target_name": item["B"]["name"]},
                        )
                        if gen_aug
                        else {"error": "Empty"}
                    )
                else:
                    gen_aug = ""
                    score_aug = {"skipped": "No peer chain"}
            except Exception as e:
                score_aug = {"error": str(e)}
                gen_aug = ""

            results.append(
                {
                    "id": idx,
                    "target": item["B"]["name"],
                    "simple": {"code": gen_simple, "score": score_simple},
                    "augmented": {"code": gen_aug, "score": score_aug},
                }
            )

        return results
