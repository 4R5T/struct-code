"""Parsing interface producing structures for graph building."""

from __future__ import annotations

from typing import Iterable, Mapping, Sequence

FileRecord = Mapping[str, object]
Snapshot = Mapping[str, object]
ParsedModule = Mapping[str, object]
ParseOutput = Mapping[str, object]


class RepoParser:
    """Turn repo files into a lightweight intermediate representation."""

    def __init__(self, languages: Sequence[str] | None = None) -> None:
        self._languages = tuple(languages or ())

    def run(self, snapshot: Snapshot) -> ParseOutput:
        """Parse the full snapshot and return modules + issues."""

        raise NotImplementedError("RepoParser.run is pending implementation")

    def parse_files(self, files: Iterable[FileRecord]) -> tuple[ParsedModule, ...]:
        """Parse a subset of files (used for incremental updates)."""

        raise NotImplementedError("RepoParser.parse_files is pending implementation")
