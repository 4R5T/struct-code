"""High-level graph interface - single entry point for repo analysis."""

from __future__ import annotations

from pathlib import Path
from typing import Sequence

from struct_rl.graph.builder import GraphBuilder, GraphData
from struct_rl.graph.loader import RepoLoader
from struct_rl.graph.parser import ParsedModule, RepoParser
from struct_rl.graph.updater import GraphDelta, GraphUpdater


class RepoGraph:
    """Complete repository graph with incremental update support.

    Usage:
        # From local path
        graph = RepoGraph.from_path("path/to/repo")

        # From git
        graph = RepoGraph.from_git("https://github.com/user/repo.git")

        # Update after file changes
        graph.update(added=[...], updated=[...], removed=[...])
    """

    def __init__(self, data: GraphData) -> None:
        self.data = data
        self.updater = GraphUpdater()

    @classmethod
    def from_path(
        cls,
        path: Path | str,
        include_globs: Sequence[str] | None = None,
        exclude_globs: Sequence[str] | None = None,
        relation_whitelist: Sequence[str] | None = None,
    ) -> RepoGraph:
        """Build graph from local repository path.

        Args:
            path: Repository root directory
            include_globs: File patterns to include (default: ["**/*.py"])
            exclude_globs: File patterns to exclude
            relation_whitelist: Only include these relation types

        Returns:
            RepoGraph with complete analysis
        """
        path = Path(path) if isinstance(path, str) else path

        # Pipeline
        loader = RepoLoader(
            include_globs=include_globs or ("**/*.py",),
            exclude_globs=exclude_globs,
        )
        snapshot = loader.run(path)

        parser = RepoParser()
        parse_output = parser.run(snapshot)

        builder = GraphBuilder(relation_whitelist=relation_whitelist)
        graph_data = builder.run(parse_output)

        return cls(graph_data)

    @classmethod
    def from_git(
        cls,
        url: str,
        branch: str = "main",
        include_globs: Sequence[str] | None = None,
        exclude_globs: Sequence[str] | None = None,
        relation_whitelist: Sequence[str] | None = None,
        cleanup: bool = True,
    ) -> RepoGraph:
        """Build graph from git repository.

        Args:
            url: Git repository URL
            branch: Branch to clone
            include_globs: File patterns to include (default: ["**/*.py"])
            exclude_globs: File patterns to exclude
            relation_whitelist: Only include these relation types
            cleanup: Remove clone after analysis

        Returns:
            RepoGraph with complete analysis
        """
        # Pipeline
        loader = RepoLoader(
            include_globs=include_globs or ("**/*.py",),
            exclude_globs=exclude_globs,
        )
        snapshot = loader.run_from_git(url, branch=branch, cleanup=cleanup)

        parser = RepoParser()
        parse_output = parser.run(snapshot)

        builder = GraphBuilder(relation_whitelist=relation_whitelist)
        graph_data = builder.run(parse_output)

        return cls(graph_data)

    def update(
        self,
        added: Sequence[ParsedModule] = (),
        updated: Sequence[ParsedModule] = (),
        removed: Sequence[str] = (),
    ) -> None:
        """Update graph incrementally.

        Args:
            added: Newly added modules
            updated: Modified modules
            removed: Removed module paths
        """
        delta = GraphDelta(
            added=tuple(added),
            updated=tuple(updated),
            removed=tuple(removed),
        )
        self.data = self.updater.run(self.data, delta)

    @property
    def nodes(self):
        """Access graph nodes by type."""
        return self.data.nodes

    @property
    def edges(self):
        """Access graph edges by relation type."""
        return self.data.edges

    @property
    def metadata(self):
        """Access graph metadata."""
        return self.data.metadata

    def to_dict(self):
        """Convert to dictionary for serialization."""
        return self.data.to_dict()

    def __repr__(self) -> str:
        return (
            f"RepoGraph("
            f"nodes={self.metadata['num_nodes']}, "
            f"edges={self.metadata['num_edges']}, "
            f"modules={self.metadata['num_modules']})"
        )


__all__ = ["RepoGraph"]
