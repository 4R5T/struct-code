"""Penalty utilities for structural violations."""

from __future__ import annotations

from ..graph.builder import RepoGraph


class ViolationPenalty:
    """Judge a repository graph for violations such as missing symbols."""

    def evaluate(self, graph: RepoGraph) -> float:
        """Return a penalty score for observed violations."""

        raise NotImplementedError("ViolationPenalty.evaluate is pending implementation")
