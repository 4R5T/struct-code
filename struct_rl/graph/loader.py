"""
Graph loading utilities.

Overview
--------
This module provides interfaces to **load** and **normalize** repository files
prior to parsing / graph construction.

Responsibilities
---------------
- Walk a repo and yield code files.
- Apply include/exclude glob filters (e.g., skip ``.git``).
- Enforce per-file size limits (optional) before downstream parsing.

Assumptions / Invariants
------------------------
- Paths are local filesystem paths (no network FS support).
- Returned file records are **pure metadata** (no file contents), unless
  explicitly stated; downstream components (e.g., parsers) decide whether to
  read contents.
- Traversal order is **not guaranteed**; tests should compare **sets**.
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import fnmatch
from typing import Iterable, Iterator, Sequence

FileRecordType = dict[str, object]
SnapshotType = dict[str, object]

@dataclass(frozen=True, slots=True)
class FileRecord:
    """Metadata describing one discovered file.

    Keys:
      path: Absolute path to the file.
      size: Size of the file in bytes (if available).
      lang: Best-effort language label (e.g., "python", "javascript").
      relpath: Path relative to the traversal root.

    Notes:
      - Additional keys may be added by downstream enrichers.
      - This is intentionally lightweight; avoid placing file *contents* here.
    """

    path: Path
    relpath: Path
    size: int | None = None
    lang: str | None = None
    
    def to_json(self) -> dict:
        # Handy if you serialize
        data = {"path": str(self.path), "relpath": str(self.relpath)}
        if self.size is not None:
            data["size"] = str(self.size)
        if self.lang is not None:
            data["lang"] = self.lang
        return data

@dataclass(frozen=True, slots=True)
class Snapshot:
    """Immutable view of a repository at traversal time.

    Attributes:
      root: Absolute traversal root.
      files: Materialized tuple of FileRecord (deterministic snapshot).
    """
    root: Path
    files: tuple[FileRecord, ...]  # materialized for immutability

    @classmethod
    def from_iterable(cls, root: Path, files: Iterable[FileRecord]) -> Snapshot:
        """Create a Snapshot from any iterable (consumed into a tuple)."""
        return cls(root=root, files=tuple(files))

    def __iter__(self) -> Iterator[FileRecord]:
        return iter(self.files)

    def __len__(self) -> int:  # small ergonomic win
        return len(self.files)

    def to_json(self) -> dict:
        return {"root": str(self.root), "files": [f.to_json() for f in self.files]}

class RepoLoader:
    """Normalize repository files before parsing.

    The loader walks a filesystem root, applies include/exclude glob filters,
    and yields normalized file records suitable for downstream parsing and
    graph construction.

    Example:
      >>> from pathlib import Path  # doctest: +SKIP
      >>> loader = RepoLoader(include_globs=("**/*.py",))  # doctest: +SKIP
      >>> for rec in loader.iter_files(Path(".")):         # doctest: +SKIP
      ...     print(rec["path"])
    """
    _EXT_LANG = {
    ".py": "python",
    ".ipynb": "python",
    ".js": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".jsx": "javascript",
    ".java": "java",
    ".go": "go",
    ".rs": "rust",
    ".cpp": "cpp",
    ".c": "c",
    ".h": "c",
    ".cs": "csharp",
    }

    def __init__(
        self,
        include_globs: Sequence[str] | None = None,
        exclude_globs: Sequence[str] | None = None,
        max_file_bytes: int | None = None,
    ) -> None:
        """
        Initialize a RepoLoader.

        Args:
          include_globs: Keep only files matching ANY of these patterns.
            Example: ``("**/*.py", "**/*.ts")``.
          exclude_globs: Exclude files/dirs matching ANY of these patterns.
            Defaults to ``("**/.git/**",)`` to skip VCS metadata.
          max_file_bytes: If set, skip files larger than this many bytes.
        """
        self._include_globs = tuple(include_globs or ())
        self._exclude_globs = tuple(exclude_globs or ("**/.git/**",))
        self._max_file_bytes = max_file_bytes
    
    @staticmethod
    def _validate_root(root: Path) -> None:
        if not root.exists() or not root.is_dir():
            raise ValueError(f"{root} is not a directory")
          
    @staticmethod
    def _matches_any(rel: Path, patterns: Sequence[str]) -> bool:
        """Match glob patterns against a *relative* path (POSIX style).

        Supports recursive patterns like '**/*.py' by also trying top-level variants.
        """
        s = rel.as_posix()
        name = rel.name

        def variants(p: str) -> set[str]:
            v = {p}
            # If pattern contains '**/', also try versions with it removed.
            if "**/" in p:
                v.add(p.replace("**/", ""))  # '**/*.py' -> '*.py'
            return v

        matched_any = False
        for p in patterns:
            for q in variants(p):
                fn_full = fnmatch.fnmatch(s, q)
                fn_name = fnmatch.fnmatch(name, q)
                if fn_full or fn_name:
                    matched_any = True
                    return True
        return matched_any
      
    def _guess_lang(self, p: Path) -> str | None:
      return self._EXT_LANG.get(p.suffix.lower())
    
    def run(self, root: Path) -> Snapshot:
        """Return a snapshot with ``root`` and ``files`` entries.

        Args:
          root: Directory to walk (must exist and be a directory).

        Raises:
          ValueError: If ``root`` does not exist or is not a directory.
          PermissionError: If traversal encounters unreadable directories/files.

        Notes:
          - Utilize Github API to download repos
          - Implementations SHOULD avoid loading all records into memory;
            return a lazy iterable where possible.
          - Order is unspecified.

        Example:
          >>> from pathlib import Path  # doctest: +SKIP
          >>> loader = RepoLoader()     # doctest: +SKIP
          >>> snap = loader.run(Path("."))   # doctest: +SKIP
          >>> isinstance(snap["root"], Path) # doctest: +SKIP
          True
        """
        root = root.resolve()
        self._validate_root(root)
        return Snapshot.from_iterable(root, self.iter_files(root))

    def iter_files(self, root: Path) -> Iterator[FileRecord]:
        """Yield file records without materializing the whole snapshot.

        Args:
          root: Directory to walk.

        Yields:
          FileRecord dictionaries with at least ``path`` and ``relpath`` keys.
          Implementations MAY include ``size`` and ``lang`` when cheap to
          compute.

        Raises:
          ValueError: If ``root`` does not exist or is not a directory.

        Performance:
          - This method SHOULD stream results (generator) to support large repos.
          - Callers who require determinism can sort results externally.

        Example:
          >>> from pathlib import Path  # doctest: +SKIP
          >>> loader = RepoLoader(exclude_globs=("**/.git/**",))  # doctest: +SKIP
          >>> next(loader.iter_files(Path(".")))  # doctest: +SKIP
          {'path': PosixPath('...'), 'relpath': PosixPath('...'), ...}
        """
        root = root.resolve()
        self._validate_root(root)

        for p in root.rglob("*"):
            if not p.is_file():
                continue

            rel = p.relative_to(root)

            # Exclude hidden files and directories
            if any(part.startswith(".") for part in rel.parts):
                continue
            
            # Exclude patterns
            if self._matches_any(rel, self._exclude_globs):
                continue

            # Includes
            if self._include_globs and not self._matches_any(rel, self._include_globs):
                continue

            # Size ceiling (if set)
            size = None
            if self._max_file_bytes is not None:
                try:
                    size_val = p.stat().st_size
                except OSError:
                    # Permission or transient FS error: skip or raise based on your needs
                    continue
                if size_val > self._max_file_bytes:
                    continue
                size = size_val

            yield FileRecord(
                path=p,
                relpath=rel,
                size=size,
                lang=self._guess_lang(p),
            )

__all__ = ["FileRecord", "Snapshot", "RepoLoader"]

def main() -> None:
    # USE FOR DEBUG
    repo_path = Path("data/tiny-scientist-main")
    loader = RepoLoader(include_globs=["**/*.py"], exclude_globs=["**/.git/**"])

    files = list(loader.iter_files(repo_path))
    snapshot = loader.run(repo_path)
    snapshot_json = snapshot.to_json()

    print("\nAs JSON:")
    for file in files:
        print(file.to_json())
        
    print(f'{snapshot_json}')

if __name__ == "__main__":
    main()

