"""Simple evaluation helper placeholder for structure/reward metrics."""

from pathlib import Path

from struct_rl.pipeline.batch_eval import batch_evaluate


def main() -> None:
    graph_paths = [Path("data/artifacts/graphs/example.pt")]
    batch_evaluate(graph_paths)


if __name__ == "__main__":
    main()
