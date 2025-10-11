"""Weisfeiler-Lehman style encoder for subgraph embeddings."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from ..graph.builder import RepoGraph


@dataclass
class WLEncoderConfig:
    """Configuration block for the WL encoder."""

    num_iterations: int = 3
    hidden_dim: int = 128


class WLEncoder:
    """Compute fast structural embeddings using WL hashing and an MLP head."""

    def __init__(self, config: WLEncoderConfig | None = None) -> None:
        self._config = config or WLEncoderConfig()

    def encode(self, graph: RepoGraph, node_id: str) -> list[float]:
        """Return an embedding vector for the requested node."""

        raise NotImplementedError("WLEncoder.encode is pending implementation")

    def parameters(self) -> list[Any]:
        """Expose learnable parameters for optimization routines."""

        raise NotImplementedError("WLEncoder.parameters is pending implementation")
