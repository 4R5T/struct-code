"""Helpers for computing diff statistics and guardrails."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class DiffStats:
    """Summary statistics for a diff."""

    added: int
    removed: int
    touched_files: int


def compute_diff_stats(diff_lines: Iterable[str]) -> DiffStats:
    """Compute simple statistics for a diff."""

    raise NotImplementedError("compute_diff_stats is pending implementation")
