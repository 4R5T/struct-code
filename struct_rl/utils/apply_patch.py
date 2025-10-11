"""Patch application helpers with light safety checks."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


@dataclass
class PatchResult:
    """Outcome of attempting to apply a patch."""

    success: bool
    touched_files: tuple[Path, ...]
    message: str = ""


class PatchApplier:
    """Apply candidate patches and rollback on failure."""

    def apply(self, repo_root: Path, diff_lines: Iterable[str]) -> PatchResult:
        """Apply the diff and return a result summary."""

        raise NotImplementedError("PatchApplier.apply is pending implementation")
