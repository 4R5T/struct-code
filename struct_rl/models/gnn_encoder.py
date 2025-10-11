"""Graph neural network encoder for richer contextual embeddings."""

from __future__ import annotations

from typing import Any

from ..graph.builder import RepoGraph


class GNNEncoder:
    """Placeholder GNN encoder that can be swapped with a real implementation."""

    def __init__(self, hidden_dim: int = 256) -> None:
        self.hidden_dim = hidden_dim

    def encode(self, graph: RepoGraph, node_id: str) -> list[float]:
        """Return an embedding vector for the requested node."""

        raise NotImplementedError("GNNEncoder.encode is pending implementation")

    def parameters(self) -> list[Any]:
        """Expose learnable parameters for optimization routines."""

        raise NotImplementedError("GNNEncoder.parameters is pending implementation")
