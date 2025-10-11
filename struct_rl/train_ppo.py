"""PPO training entry point with lazy initialization hooks."""

from __future__ import annotations

from pathlib import Path

from .pipeline.build_graph import build_graph
from .pipeline.build_prototypes import build_prototypes
from .repo_graph_env import RepoGraphEnv


def train_ppo(repo_root: Path, graph_cache: Path, proto_cache: Path | None = None) -> None:
    """Lazy-init dependencies and launch PPO training."""

    _ = (repo_root, graph_cache, proto_cache)
    raise NotImplementedError("train_ppo is pending implementation")


def main() -> None:
    """CLI entry point mirroring the project README command."""

    raise NotImplementedError("train_ppo.main is pending implementation")


if __name__ == "__main__":  # pragma: no cover
    main()
