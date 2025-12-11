"""Parse Python files and extract AST structures."""

from __future__ import annotations

import ast
from collections.abc import Sequence
from dataclasses import dataclass

from struct_code.graph.loader import FileRecord, Snapshot


@dataclass(frozen=True)
class ASTNode:
    """Represents a code structure (function/class/statement)."""

    node_id: str
    node_type: str  # "function", "class", "statement"
    name: str
    start_line: int
    end_line: int
    attributes: dict | None = None

    def __post_init__(self):
        if self.attributes is None:
            object.__setattr__(self, "attributes", {})


@dataclass(frozen=True)
class Import:
    """Import statement."""

    module_name: str
    imported_names: tuple[str, ...] = ()
    is_from: bool = False
    line_no: int = 0


@dataclass(frozen=True)
class Call:
    """Function call."""

    caller_id: str
    callee_name: str
    line_no: int


@dataclass(frozen=True)
class Inheritance:
    """Class inheritance relationship."""

    child_class_name: str
    parent_class_name: str


@dataclass(frozen=True)
class DataFlow:
    """Variable usage (Load/Store)."""

    scope_id: str
    variable_name: str
    ctx_type: str  # "Load", "Store", "Del"
    line_no: int


@dataclass(frozen=True)
class ParsedModule:
    """Parsed module with AST structures."""

    file_path: str
    relative_path: str
    content: str
    nodes: tuple[ASTNode, ...]
    imports: tuple[Import, ...]
    calls: tuple[Call, ...]
    inheritance: tuple[Inheritance, ...]
    data_flow: tuple[DataFlow, ...] = ()
    parse_errors: tuple[str, ...] = ()


@dataclass(frozen=True)
class ParseOutput:
    """Complete parse result."""

    modules: tuple[ParsedModule, ...]
    parse_issues: dict[str, str] | None = None

    def __post_init__(self):
        if self.parse_issues is None:
            object.__setattr__(self, "parse_issues", {})


class PythonASTExtractor(ast.NodeVisitor):
    """Extract structures from Python AST."""

    def __init__(self, file_path: str, relative_path: str):
        self.file_path = file_path
        self.relative_path = relative_path
        self.scope_stack: list[str] = []

        self.nodes: list[ASTNode] = []
        self.imports: list[Import] = []
        self.calls: list[Call] = []
        self.inheritance: list[Inheritance] = []
        self.data_flow: list[DataFlow] = []

    def visit_FunctionDef(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        """Visit function definition."""
        scope = self.scope_stack[-1] if self.scope_stack else self.relative_path
        node_id = f"{scope}::{node.name}"

        self.nodes.append(
            ASTNode(
                node_id=node_id,
                node_type="function",
                name=node.name,
                start_line=node.lineno,
                end_line=node.end_lineno or node.lineno,
                attributes={
                    "async": isinstance(node, ast.AsyncFunctionDef),
                    "is_private": node.name.startswith("_"),
                    "num_args": len(node.args.args),
                    "args": [arg.arg for arg in node.args.args],
                    "has_varargs": node.args.vararg is not None,
                    "has_kwargs": node.args.kwarg is not None,
                },
            )
        )

        # Visit nested structures
        self.scope_stack.append(node_id)
        self.generic_visit(node)
        self.scope_stack.pop()

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self.visit_FunctionDef(node)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        """Visit class definition."""
        scope = self.scope_stack[-1] if self.scope_stack else self.relative_path
        node_id = f"{scope}::{node.name}"

        # Track inheritance
        for base in node.bases:
            if isinstance(base, ast.Name):
                self.inheritance.append(
                    Inheritance(child_class_name=node.name, parent_class_name=base.id)
                )

        self.nodes.append(
            ASTNode(
                node_id=node_id,
                node_type="class",
                name=node.name,
                start_line=node.lineno,
                end_line=node.end_lineno or node.lineno,
                attributes={
                    "num_methods": len(
                        [n for n in node.body if isinstance(n, ast.FunctionDef)]
                    )
                },
            )
        )

        # Visit nested structures
        self.scope_stack.append(node_id)
        self.generic_visit(node)
        self.scope_stack.pop()

    def visit_Import(self, node: ast.Import) -> None:
        """Visit import statement."""
        for alias in node.names:
            self.imports.append(
                Import(
                    module_name=alias.name,
                    imported_names=(),
                    is_from=False,
                    line_no=node.lineno,
                )
            )
        self.generic_visit(node)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        """Visit from...import statement."""
        if node.module:
            names = tuple(alias.name for alias in node.names)
            self.imports.append(
                Import(
                    module_name=node.module,
                    imported_names=names,
                    is_from=True,
                    line_no=node.lineno,
                )
            )
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        """Visit function call."""
        caller_id = (
            self.scope_stack[-1] if self.scope_stack else self.relative_path
        )

        # Extract callee name
        callee_name = None
        if isinstance(node.func, ast.Name):
            callee_name = node.func.id
        elif isinstance(node.func, ast.Attribute):
            callee_name = node.func.attr

        if callee_name:
            self.calls.append(
                Call(caller_id=caller_id, callee_name=callee_name, line_no=node.lineno)
            )

        self.generic_visit(node)

    def visit_Name(self, node: ast.Name) -> None:
        """Track variable usage."""
        scope = self.scope_stack[-1] if self.scope_stack else self.relative_path
        ctx_type = "Load"
        if isinstance(node.ctx, ast.Store):
            ctx_type = "Store"
        elif isinstance(node.ctx, ast.Del):
            ctx_type = "Del"

        self.data_flow.append(
            DataFlow(
                scope_id=scope,
                variable_name=node.id,
                ctx_type=ctx_type,
                line_no=node.lineno,
            )
        )
        # No generic visit needed for Name as it's a leaf

    def visit_If(self, node: ast.If) -> None:
        """Track control flow statements."""
        self._add_statement("if", node)
        self.generic_visit(node)

    def visit_For(self, node: ast.For) -> None:
        self._add_statement("for", node)
        self.generic_visit(node)

    def visit_While(self, node: ast.While) -> None:
        self._add_statement("while", node)
        self.generic_visit(node)

    def visit_With(self, node: ast.With) -> None:
        self._add_statement("with", node)
        self.generic_visit(node)

    def visit_Try(self, node: ast.Try) -> None:
        self._add_statement("try", node)
        self.generic_visit(node)

    def _add_statement(self, stmt_type: str, node: ast.AST) -> None:
        """Add control flow statement."""
        scope = self.scope_stack[-1] if self.scope_stack else self.relative_path
        node_id = f"{scope}::{stmt_type}_{node.lineno}"

        self.nodes.append(
            ASTNode(
                node_id=node_id,
                node_type="statement",
                name=stmt_type,
                start_line=node.lineno,
                end_line=getattr(node, "end_lineno", node.lineno),
                attributes={"kind": stmt_type},
            )
        )

    def parse(self) -> tuple:
        """Return collected structures."""
        return (
            tuple(self.nodes),
            tuple(self.imports),
            tuple(self.calls),
            tuple(self.inheritance),
            tuple(self.data_flow),
        )


class RepoParser:
    """Parse Python repository files."""

    def __init__(self, languages: Sequence[str] | None = None) -> None:
        self._languages = tuple(languages or ("python",))

    def parse_files(self, files: list[FileRecord]) -> list[ParsedModule]:
        """Parse a list of FileRecord objects, returning ParsedModule list."""
        parsed_modules = []

        for file_record in files:
            path_str = str(file_record.path)
            relpath_str = str(file_record.relpath)
            content = file_record.content
            lang = file_record.lang

            # Skip non-Python
            if lang and lang != "python":
                continue

            # Skip empty
            if not content:
                continue

            # Parse
            try:
                parsed = RepoParser.parse_single_file(path_str, relpath_str, content)
                parsed_modules.append(parsed)
            except Exception:
                pass  # Skip files that fail to parse

        return parsed_modules

    def run(self, snapshot: Snapshot) -> ParseOutput:
        """Parse all files in snapshot."""
        files = (
            snapshot.files if hasattr(snapshot, "files") else snapshot.get("files", [])
        )

        parsed_modules = []
        parse_issues = {}

        for file_record in files:
            if isinstance(file_record, FileRecord):
                path_str = str(file_record.path)
                relpath_str = str(file_record.relpath)
                content = file_record.content
                lang = file_record.lang
            else:
                path_str = str(file_record.get("path", ""))
                relpath_str = str(file_record.get("relpath", ""))
                content = file_record.get("content", "")
                lang = file_record.get("lang", None)

            # Skip non-Python
            if lang and lang != "python":
                continue

            # Skip empty
            if not content:
                continue

            # Parse
            try:
                parsed = RepoParser.parse_single_file(path_str, relpath_str, content)
                parsed_modules.append(parsed)

                if parsed.parse_errors:
                    parse_issues[relpath_str] = "; ".join(parsed.parse_errors)
            except Exception as e:
                parse_issues[relpath_str] = f"Failed: {str(e)}"

        return ParseOutput(modules=tuple(parsed_modules), parse_issues=parse_issues)

    @staticmethod
    def parse_single_file(
        file_path: str, relative_path: str, content: str
    ) -> ParsedModule:
        """Parse a single Python file."""
        try:
            tree = ast.parse(content, filename=file_path)
        except SyntaxError as e:
            return ParsedModule(
                file_path=file_path,
                relative_path=relative_path,
                content=content,
                nodes=(),
                imports=(),
                calls=(),
                inheritance=(),
                data_flow=(),
                parse_errors=(f"Syntax error: {e}",),
            )

        extractor = PythonASTExtractor(file_path, relative_path)
        extractor.visit(tree)
        nodes, imports, calls, inheritance, data_flow = extractor.parse()

        return ParsedModule(
            file_path=file_path,
            relative_path=relative_path,
            content=content,
            nodes=nodes,
            imports=imports,
            calls=calls,
            inheritance=inheritance,
            data_flow=data_flow,
        )


__all__ = [
    "ASTNode",
    "Import",
    "Call",
    "Inheritance",
    "DataFlow",
    "ParsedModule",
    "ParseOutput",
    "RepoParser",
]
