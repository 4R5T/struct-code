"""Repository ingestion interface."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable, Iterator

FileRecord = dict[str, object]
Snapshot = dict[str, object]


class RepoLoader:
    """Normalize repository files before parsing."""

    def __init__(
        self,
        include_globs: Iterable[str] | None = None,
        exclude_globs: Iterable[str] | None = None,
        max_file_bytes: int | None = None,
    ) -> None:
        self._include_globs = tuple(include_globs or ())
        self._exclude_globs = tuple(exclude_globs or ("**/.git/**",))
        self._max_file_bytes = max_file_bytes

    def run(self, root: Path) -> Snapshot:
        """Return a snapshot with ``root`` and ``files`` entries."""

        raise NotImplementedError("RepoLoader.run is pending implementation")

    def iter_files(self, root: Path) -> Iterator[FileRecord]:
        """Yield file records without materializing the whole snapshot."""

        raise NotImplementedError("RepoLoader.iter_files is pending implementation")
