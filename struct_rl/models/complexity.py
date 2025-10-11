"""Structural complexity penalties."""

from __future__ import annotations

from ..graph.builder import RepoGraph


class ComplexityPenalty:
    """Compute penalty terms based on repo graph complexity deltas."""

    def evaluate(self, previous: RepoGraph, current: RepoGraph) -> float:
        """Return a penalty reflecting added complexity."""

        raise NotImplementedError("ComplexityPenalty.evaluate is pending implementation")
