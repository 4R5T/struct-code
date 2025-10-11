"""Similarity scoring utilities for structural alignment."""

from __future__ import annotations

from typing import Iterable


class SimilarityScorer:
    """Compute similarity between generated structures and prototypes or neighbors."""

    def score(self, embedding: Iterable[float], reference: Iterable[float]) -> float:
        """Return a scalar similarity score."""

        raise NotImplementedError("SimilarityScorer.score is pending implementation")
