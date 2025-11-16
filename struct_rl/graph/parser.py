"""Parsing interface producing structures for graph building."""

from __future__ import annotations

import ast
from collections.abc import Iterable, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any
import json

from struct_rl.graph.loader import FileRecord, Snapshot


@dataclass(frozen=True, slots=True)
class ParsedModule:
    """Parsed representation of a single source file for graph building.

    Attributes:
        path: Absolute path to the file.
        relpath: Path relative to repo root.
        language: Detected language label.
        symbols: List of top-level symbols (functions/classes).
        dependencies: List of imported modules/files.
        size: File size in bytes (optional).
        docstring: Top-level docstring (optional).
        issues: List of parse errors (optional).
    """
    path: Path
    relpath: Path
    language: str | None
    symbols: list[str]
    dependencies: list[str]
    size: int | None = None
    docstring: str | None = None
    issues: list[str] | None = None

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["path"] = str(d["path"])
        d["relpath"] = str(d["relpath"])
        return d
    
    def pretty(self) -> str:
        # Use indent and sort_keys for pretty JSON output
        return json.dumps(self.to_dict(), indent=2, sort_keys=True)

@dataclass(frozen=True, slots=True)
class ParsedOutput:
    """Result of parsing a batch of files.

    Attributes:
        modules: List of ParsedModule objects.
        issues: List of error dicts, each with 'file' and 'error'.
    """
    modules: list[ParsedModule]
    issues: list[dict[str, Any]]

    def to_dict(self) -> dict[str, Any]:
        return {
            "modules": [m.to_dict() for m in self.modules],
            "issues": self.issues,
        }


class RepoParser:
    """Turn repo files into a lightweight intermediate representation."""

    def __init__(self, languages: Sequence[str] | None = None) -> None:
        # intialize language/s for parsing
        if not languages or not any(languages):
            raise ValueError("You must specify at least one language for RepoParser.")
        self._languages = tuple(languages)

    def run(self, snapshot: Snapshot) -> ParsedOutput:
        parsed_modules = []
        issues = []

        for file_record in snapshot.files:
            # extracting files with matching languages specified for parser
            if self._languages and file_record.lang not in self._languages:
                continue

            try:
                parsed_module = self._parse_file(file_record)
                parsed_modules.append(parsed_module)
                
                # Check if the module has internal parsing issues and propagate them
                if parsed_module.issues:
                    for issue in parsed_module.issues:
                        issues.append({"file": str(file_record.path), "error": issue})
                        
            except Exception as e:
                issues.append({"file": str(file_record.path), f"{type(e).__name__}": str(e)})

        return ParsedOutput(modules=parsed_modules, issues=issues)

    def _parse_file(self, file_record: FileRecord) -> ParsedModule:
        path = file_record.path
        relpath = file_record.relpath
        language = file_record.lang
        size = file_record.size

        docstring = None
        symbols = []
        dependencies = []
        issues = []

        try:
            with path.open("r", encoding="utf-8") as f:
                content = f.read()

            if language == "python":
                tree = ast.parse(content)
                docstring = ast.get_docstring(tree)
                symbols = [node.name for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.ClassDef))]
                dependencies = [
                    n.module if isinstance(n, ast.ImportFrom) and n.module else n.names[0].name
                    for n in ast.walk(tree)
                    if isinstance(n, ast.Import) or isinstance(n, ast.ImportFrom)
                ]
            else:
                # Placeholder for other languages
                symbols = self._extract_symbols(content)
                dependencies = self._extract_dependencies(content)
        except Exception as e:
            issues.append(str(e))

        return ParsedModule(
            path=path,
            relpath=relpath,
            language=language,
            symbols=symbols,
            dependencies=dependencies,
            size=size,
            docstring=docstring,
            issues=issues if issues else None,
        )

    def _extract_symbols(self, content: str) -> list[str]:
        """Extract symbols (e.g., functions, classes) from the file content."""
        # Placeholder logic (use a real parser for the language)
        return ["symbol1", "symbol2"]

    def _extract_dependencies(self, content: str) -> list[str]:
        """Extract dependencies (e.g., imports) from the file content."""
        # Placeholder logic (use a real parser for the language)
        return ["dependency1", "dependency2"]
    
def main() -> None:
    # USE FOR DEBUG
    from struct_rl.graph.loader import RepoLoader
    repo_path = Path("data/tiny-scientist-main")
    loader = RepoLoader(include_globs=["**/*.py"])
    snapshot = loader.run(repo_path)
    parser = RepoParser(languages=["python"])
    output = parser.run(snapshot)
    print(f'output.issues: {output.issues}')
    for mod in output.modules:
        print(mod.pretty())

__all__ = ["ParsedModule", "ParsedOutput", "RepoParser"]

if __name__ == "__main__":
    main()
