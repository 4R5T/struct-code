"""Minimal end-to-end placeholder for graph → prototype → RL."""

from pathlib import Path

from struct_rl.pipeline.build_graph import build_graph
from struct_rl.pipeline.build_prototypes import build_prototypes
from struct_rl.train_ppo import train_ppo


def main() -> None:
    repo_root = Path(".")
    graph_cache = Path("data/artifacts/graphs/example.pt")
    proto_cache = Path("data/artifacts/prototypes/example.pkl")
    build_graph(repo_root)
    build_prototypes(graph_cache)
    train_ppo(repo_root, graph_cache, proto_cache)


if __name__ == "__main__":
    main()
