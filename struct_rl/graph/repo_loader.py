"""Repository ingestion utilities."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class RepoFile:
    """Lightweight representation of a source file to feed later stages."""

    path: Path
    content: str


@dataclass(frozen=True)
class RepoSnapshot:
    """Normalized view over all repository files returned by the loader."""

    root: Path
    files: tuple[RepoFile, ...]


class RepoLoader:
    """Load repository files while respecting simple inclusion/exclusion rules."""

    def __init__(self, include_globs: Iterable[str] | None = None, exclude_globs: Iterable[str] | None = None) -> None:
        self._include_globs = tuple(include_globs or ())
        self._exclude_globs = tuple(exclude_globs or ())

    def load(self, root: Path) -> RepoSnapshot:
        """Materialize a snapshot of the repository rooted at ``root``."""

        raise NotImplementedError("RepoLoader.load is pending implementation")
