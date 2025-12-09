"""Load repository files and create snapshots."""

from __future__ import annotations

import fnmatch
import shutil
import tempfile
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path

try:
    import git
except ImportError:
    git = None


@dataclass(frozen=True, slots=True)
class FileRecord:
    """Metadata and content for a single file."""

    path: Path
    relpath: Path
    content: str
    lang: str | None = None
    size: int = 0

    def to_json(self) -> dict:
        return {
            "path": str(self.path),
            "relpath": str(self.relpath),
            "content": self.content,
            "size": self.size,
            "lang": self.lang,
        }


@dataclass(frozen=True, slots=True)
class Snapshot:
    """Immutable snapshot of repository files."""

    root: Path
    files: tuple[FileRecord, ...]

    @classmethod
    def from_iterable(cls, root: Path, files: Iterable[FileRecord]) -> Snapshot:
        return cls(root=root, files=tuple(files))

    def __iter__(self) -> Iterator[FileRecord]:
        return iter(self.files)

    def __len__(self) -> int:
        return len(self.files)

    def to_json(self) -> dict:
        return {"root": str(self.root), "files": [f.to_json() for f in self.files]}


class RepoLoader:
    """Load repository files with glob filtering."""

    _EXT_LANG = {
        ".py": "python",
        ".ipynb": "python",
        ".js": "javascript",
        ".ts": "typescript",
        ".java": "java",
        ".go": "go",
        ".rs": "rust",
        ".cpp": "cpp",
        ".c": "c",
    }

    def __init__(
        self,
        include_globs: Sequence[str] | None = None,
        exclude_globs: Sequence[str] | None = None,
        max_file_bytes: int | None = None,
    ) -> None:
        self._include_globs = tuple(include_globs or ())
        self._exclude_globs = tuple(exclude_globs or ("**/.git/**",))
        self._max_file_bytes = max_file_bytes

    def run(self, root: Path) -> Snapshot:
        """Load files from local directory."""
        root = root.resolve()
        self._validate_root(root)
        return Snapshot.from_iterable(root, self.iter_files(root))

    def run_from_git(
        self,
        url: str,
        branch: str = "main",
        cleanup: bool = True,
    ) -> Snapshot:
        """Clone Git repo and load files."""
        if git is None:
            raise RuntimeError(
                "gitpython is not installed. Install it to use run_from_git."
            )

        clone_dir = Path(tempfile.mkdtemp(prefix="repo_clone_"))

        try:
            git.Repo.clone_from(
                url,
                clone_dir,
                branch=branch,
                depth=1,
                single_branch=True,
            )
            snapshot = self.run(clone_dir)
            return snapshot
        finally:
            if cleanup and clone_dir.exists():
                shutil.rmtree(clone_dir)

    def iter_files(self, root: Path) -> Iterator[FileRecord]:
        """Iterate over matching files."""
        root = root.resolve()
        self._validate_root(root)

        for p in root.rglob("*"):
            if not p.is_file():
                continue

            rel = p.relative_to(root)

            # Skip hidden files/dirs
            if any(part.startswith(".") for part in rel.parts):
                continue

            # Apply exclude patterns
            if self._matches_any(rel, self._exclude_globs):
                continue

            # Apply include patterns
            if self._include_globs and not self._matches_any(rel, self._include_globs):
                continue

            # Check size limit
            try:
                size = p.stat().st_size
                if self._max_file_bytes and size > self._max_file_bytes:
                    continue
            except OSError:
                continue

            # Read content
            try:
                content = p.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue

            yield FileRecord(
                path=p,
                relpath=rel,
                content=content,
                size=size,
                lang=self._guess_lang(p),
            )

    @staticmethod
    def _validate_root(root: Path) -> None:
        if not root.exists() or not root.is_dir():
            raise ValueError(f"{root} is not a directory")

    @staticmethod
    def _matches_any(rel: Path, patterns: Sequence[str]) -> bool:
        """Match glob patterns against relative path."""
        s = rel.as_posix()
        name = rel.name

        for p in patterns:
            # Try direct pattern
            if fnmatch.fnmatch(s, p) or fnmatch.fnmatch(name, p):
                return True
            # Try without **/ prefix
            if "**/" in p:
                simplified = p.replace("**/", "")
                if fnmatch.fnmatch(s, simplified) or fnmatch.fnmatch(name, simplified):
                    return True
        return False

    def _guess_lang(self, p: Path) -> str | None:
        return self._EXT_LANG.get(p.suffix.lower())


__all__ = ["FileRecord", "Snapshot", "RepoLoader"]
