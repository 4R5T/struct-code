"""Example: extract subgraph context and query a model (local or remote stub)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from struct_rl.graph import RepoGraph, format_subgraph_text
from struct_rl.models.model_api import LocalHFCaller, RemoteLLMCaller
from struct_rl.utils.llm_backend import OpenAIBackend

REPO_URL = "https://github.com/ulab-uiuc/tiny-scientist.git"
DEFAULT_QUERY = (
    "Implement the function tiny_scientist/utils/llm.py::get_batch_responses_from_llm "
    "that orchestrates create_client and get_response_from_llm calls so it can batch "
    "prompts while reusing the repo-specific client objects and tools."
)

def pick_root_id(graph: RepoGraph, node_type: str | None) -> str:
    """Pick the first available node of the requested type."""
    if node_type and node_type in graph.nodes and graph.nodes[node_type]:
        return graph.nodes[node_type][0].node_id
    # Fallback to any node
    for nodes in graph.nodes.values():
        if nodes:
            return nodes[0].node_id
    raise RuntimeError("No nodes found in graph")


def pick_root_by_query(graph: RepoGraph, query: str, preferred_type: str | None) -> str:
    """Choose a node whose id/name best matches the query tokens."""
    tokens = {t.lower() for t in query.split() if t}
    candidates: list[tuple[int, str]] = []

    def score_node(node) -> int:
        score = 0
        nid = node.node_id.lower()
        name = (node.name or "").lower()
        for t in tokens:
            if t in nid:
                score += 2
            if t in name:
                score += 1
        return score

    for node_type, nodes in graph.nodes.items():
        if preferred_type and node_type != preferred_type:
            continue
        for node in nodes:
            score = score_node(node)
            if score > 0:
                candidates.append((score, node.node_id))

    if candidates:
        candidates.sort(reverse=True)
        return candidates[0][1]

    # Fallback if nothing matched query
    return pick_root_id(graph, preferred_type)


def main() -> None:
    parser = argparse.ArgumentParser()
    # Repo source selection
    parser.add_argument("--repo-root", type=Path, default=Path("."), help="Local repo root")
    parser.add_argument("--git-url", type=str, help="Optional Git URL to clone and analyze")
    parser.add_argument("--branch", type=str, default="main")
    # File filters
    parser.add_argument("--include", nargs="*", default=["**/*.py"])
    parser.add_argument("--exclude", nargs="*", default=["**/.git/**"])
    # Query-driven subgraph selection
    parser.add_argument(
        "--query",
        type=str,
        default=DEFAULT_QUERY,
        help="User query/task to guide subgraph selection; defaults to a function-implementation prompt for tiny-scientist.",
    )
    parser.add_argument("--node-type", type=str, default="function", help="Root node type preference")
    parser.add_argument("--root-id", type=str, help="Explicit root node id to extract around")
    parser.add_argument("--max-depth", type=int, default=4)
    parser.add_argument("--relations", nargs="*", help="Relation whitelist, e.g. imports calls contains")
    parser.add_argument("--node-types", nargs="*", help="Node type whitelist, e.g. file function class")
    parser.add_argument("--max-nodes", type=int, help="Cap nodes in subgraph")
    parser.add_argument("--max-edges", type=int, help="Cap edges in subgraph")
    parser.add_argument("--strip-attrs", action="store_true", help="Drop attributes to shrink context")
    # Model selection and generation params
    parser.add_argument(
        "--model-type",
        choices=["local", "remote"],
        default="remote",
        help="Use a local HF model or a remote backend stub",
    )
    parser.add_argument("--local-model-path", type=str, help="Path or HF id for local model")
    parser.add_argument("--max-new-tokens", type=int, default=256)
    parser.add_argument("--temperature", type=float, default=0.2)
    parser.add_argument("--top-p", type=float, default=0.9)
    parser.add_argument("--keep-clone", action="store_true", help="Keep the git clone on disk")
    # Remote API auth/model selection
    parser.add_argument("--api-key", type=str, help="API key for remote provider (env OPENAI_API_KEY fallback)")
    parser.add_argument("--remote-model", type=str, default="gpt-4o-mini", help="Remote model name (e.g., gpt-4o-mini)")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("results/model_eval_output.json"),
        help="Path to save JSON output (prompt model response)",
    )
    args = parser.parse_args()

    # Build graph from Git repository
    print(f"Cloning and analyzing: {REPO_URL}")
    graph = RepoGraph.from_git(url=REPO_URL, branch="main", cleanup=True)
    root_id = args.root_id or pick_root_by_query(graph, args.query, args.node_type)

    subgraph = graph.extract_subgraph(
        root_id=root_id,
        max_depth=args.max_depth,
        relation_whitelist=args.relations,
        node_types=args.node_types,
        max_nodes=args.max_nodes,
        max_edges=args.max_edges,
        include_attributes=not args.strip_attrs,
    )
    prompt = f"User query:\n{args.query}\n\nContext:\n{format_subgraph_text(subgraph)}"

    if args.model_type == "local":
        if not args.local_model_path:
            raise ValueError("Provide --local-model-path for local model evaluation")
        caller = LocalHFCaller(
            model_path=args.local_model_path,
            max_new_tokens=args.max_new_tokens,
            temperature=args.temperature,
            top_p=args.top_p,
        )
    else:
        backend = OpenAIBackend(api_key=args.api_key, model_name=args.remote_model)
        caller = RemoteLLMCaller(backend, temperature=args.temperature, top_p=args.top_p)

    # print(f"\n=== Prompt ({len(prompt.splitlines())} lines) ===\n{prompt}\n")
    output = caller.generate(prompt, max_new_tokens=args.max_new_tokens)
    print("=== Model output ===")
    print(output)
    
    # Write human-readable TXT summary (avoid saving full prompt)
    txt_path = args.output.with_suffix(".txt")
    txt_path.parent.mkdir(parents=True, exist_ok=True)

    preview = prompt[:500].rstrip()  # short preview instead of whole prompt
    if len(prompt) > 500:
        preview += "\n\n[truncated prompt preview; full prompt omitted]\n"

    with txt_path.open("w", encoding="utf-8") as fh:
        fh.write(f"Repository: {REPO_URL}\n")
        fh.write(f"Root ID: {root_id}\n")
        fh.write(f"Model type: {args.model_type}\n")
        fh.write(f"Model: {args.remote_model if args.model_type == 'remote' else args.local_model_path}\n")
        fh.write(f"Query: {args.query}\n")
        fh.write(f"Prompt lines: {len(prompt.splitlines())}\n")
        fh.write("\n--- Prompt preview (first 500 chars) ---\n")
        fh.write(preview + "\n")
        fh.write("\n--- Model output ---\n")
        fh.write(output + "\n")

    print(f"Saved human-readable results to: {txt_path}")


if __name__ == "__main__":
    main()
