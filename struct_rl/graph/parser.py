"""Parsing utilities producing an intermediate representation for graph building."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from .repo_loader import RepoFile


@dataclass(frozen=True)
class Symbol:
    """A discovered symbol with optional relationships recorded for graph assembly."""

    name: str
    kind: str
    location: Path


@dataclass(frozen=True)
class ParsedFile:
    """Parsed output containing symbols and dependency edges for one file."""

    file: RepoFile
    symbols: tuple[Symbol, ...]
    edges: tuple[tuple[str, str], ...]


class RepoParser:
    """Parse repository files into IR that feeds the heterogeneous graph builder."""

    def parse(self, files: Iterable[RepoFile]) -> tuple[ParsedFile, ...]:
        """Parse each file into an intermediate representation."""

        raise NotImplementedError("RepoParser.parse is pending implementation")
