from pathlib import Path
from struct_rl.graph.parser import RepoParser , ParsedModule, ParsedOutput
from struct_rl.graph.loader import RepoLoader
import logging
import pytest

# ============================================================================
# Fixtures
# ============================================================================

@pytest.fixture
def python_parser():
    """Fixture for a Python-only parser."""
    return RepoParser(languages=["python"])


@pytest.fixture
def multi_lang_parser():
    """Fixture for a multi-language parser."""
    return RepoParser(languages=["python", "typescript"])


@pytest.fixture
def loader():
    """Fixture for a RepoLoader with common settings."""
    return RepoLoader(include_globs=["**/*.py", "**/*.ts"], exclude_globs=["**/.git/**"])

# ============================================================================
# Basic Functionality Tests
# ============================================================================

@pytest.mark.parametrize(
    "repo_path, languages, expected_min_modules",
    [
        (Path("data/test_repo1"), ["python"], 1),
        (Path("data/test_repo2"), ["python"], 1),
        (Path("data/test_repo1"), ["typescript"], 0),  # No TS files in test_repo1
    ]
)
def test_parser_basic(repo_path, languages, expected_min_modules):
    # Arrange
    loader = RepoLoader(include_globs=["**/*.py", "**/*.ts"])
    snapshot = loader.run(repo_path)
    parser = RepoParser(languages=languages)

    # Act
    output = parser.run(snapshot)

    # Assert
    assert isinstance(output, ParsedOutput)
    assert len(output.modules) >= expected_min_modules
    for mod in output.modules:
        assert isinstance(mod, ParsedModule)
        assert mod.language in languages
        assert isinstance(mod.symbols, list)
        assert isinstance(mod.dependencies, list)
        
@pytest.mark.parametrize(
    "repo_path, languages, expected_min_modules, expected_languages",
    [
        (Path("data/test_repo1"), ["python"], 2, {"python"}),
        (Path("data/test_repo2"), ["python"], 2, {"python"}),
        (Path("data/test_repo1"), ["typescript"], 1, {"typescript"}),
        (Path("data/test_repo1"), ["python", "typescript"], 3, {"python", "typescript"}),
    ],
)
def test_parser_basic_functionality(
    repo_path, languages, expected_min_modules, expected_languages, loader
):
    """Test basic parsing across different languages and repositories."""
    # Arrange
    snapshot = loader.run(repo_path)
    parser = RepoParser(languages=languages)

    # Act
    output = parser.run(snapshot)

    # Assert
    assert isinstance(output, ParsedOutput)
    assert len(output.modules) >= expected_min_modules
    assert all(isinstance(mod, ParsedModule) for mod in output.modules)
    assert all(mod.language in expected_languages for mod in output.modules)
    assert all(isinstance(mod.symbols, list) for mod in output.modules)
    assert all(isinstance(mod.dependencies, list) for mod in output.modules)

        
@pytest.mark.parametrize(
    "repo_path",
    [
        Path("data/empty_repo"),
    ]
)
def test_parser_empty_repo(repo_path):
    # Arrange
    loader = RepoLoader(include_globs=["**/*.py"])
    snapshot = loader.run(repo_path)
    parser = RepoParser(languages=["python"])

    # Act
    output = parser.run(snapshot)

    # Assert
    assert isinstance(output, ParsedOutput)
    assert len(output.modules) == 0
    assert output.issues == []
    
@pytest.mark.parametrize(
    "repo_path, include_globs, expected_count",
    [
        (Path("data/empty_repo"), ["**/*.py"], 0),
        (Path("data/test_repo1"), ["**/*.xyz"], 0),  # No files match
    ],
)
def test_parser_empty_results(repo_path, include_globs, expected_count, python_parser):
    """Test parser behavior with empty file sets."""
    # Arrange
    loader = RepoLoader(include_globs=include_globs)
    snapshot = loader.run(repo_path)

    # Act
    output = python_parser.run(snapshot)

    # Assert
    assert isinstance(output, ParsedOutput)
    assert len(output.modules) == expected_count
    assert output.issues == []
    
# ============================================================================
# Language Filtering Tests
# ============================================================================

@pytest.mark.parametrize(
    "languages, expected_langs_in_output",
    [
        (["python"], {"python"}),
        (["typescript"], {"typescript"}),
        (["python", "typescript"], {"python", "typescript"}),
    ],
)
def test_parser_language_filtering(languages, expected_langs_in_output, loader):
    """Test that parser correctly filters files by language."""
    # Arrange
    repo_path = Path("data/test_repo1")
    snapshot = loader.run(repo_path)
    parser = RepoParser(languages=languages)

    # Act
    output = parser.run(snapshot)

    # Assert
    actual_langs = {mod.language for mod in output.modules}
    assert actual_langs.issubset(expected_langs_in_output)

@pytest.mark.parametrize(
    "repo_path, languages",
    [
        (Path("data/test_repo_with_unsupported"), ["python"]),
    ]
)
def test_parser_unsupported_language(repo_path, languages):
    # Arrange
    loader = RepoLoader()
    snapshot = loader.run(repo_path)
    parser = RepoParser(languages=languages)

    # Act
    output = parser.run(snapshot)

    # Assert
    # Should skip unsupported files
    assert all(mod.language in languages for mod in output.modules)
    # If all files are unsupported, modules should be empty
    if len(snapshot.files) > 0 and all(f.lang not in languages for f in snapshot.files):
        assert len(output.modules) == 0
        
def test_parser_ignores_unsupported_languages(loader):
    """Test that parser skips files with unsupported languages."""
    # Arrange
    repo_path = Path("data/test_repo_with_unsupported")
    snapshot = loader.run(repo_path)
    parser = RepoParser(languages=["python"])

    # Act
    output = parser.run(snapshot)

    # Assert
    assert all(mod.language == "python" for mod in output.modules)

# ============================================================================
# Error Handling Tests
# ============================================================================
        
@pytest.mark.parametrize(
    "file_content, expected_error_keyword",
    [
        ("def foo(:\n    pass", "syntax"),
        ("def foo():\n  return\n    x = 1", "unexpected"),
        ("class Foo\n    pass", "expected"),
        ("import", "syntax"),
    ],
)
def test_parser_syntax_errors(tmp_path, file_content, expected_error_keyword, python_parser, caplog):
    """Test parser handling of various syntax errors."""
    # Arrange
    bad_file = tmp_path / "bad.py"
    bad_file.write_text(file_content)
    loader = RepoLoader(include_globs=["*.py"])
    snapshot = loader.run(tmp_path)

    # Act
    with caplog.at_level(logging.INFO):
        output = python_parser.run(snapshot)
        logging.info(f"Issues: {output.issues}")

    # Assert
    assert len(output.issues) > 0
    assert any(expected_error_keyword in issue["error"].lower() for issue in output.issues)
    
def test_parser_permission_error(tmp_path, python_parser):
    """Test parser handling of permission errors."""
    # Arrange
    perm_file = tmp_path / "perm.py"
    perm_file.write_text("def foo(): pass")
    perm_file.chmod(0o000)
    loader = RepoLoader(include_globs=["*.py"])
    snapshot = loader.run(tmp_path)

    # Act
    output = python_parser.run(snapshot)

    # Assert
    assert any("permission" in issue["error"].lower() for issue in output.issues)
    
    # Cleanup
    perm_file.chmod(0o644)
    
# TODO look at this error
def test_parser_no_language_specified():
    # Arrange / Act / Assert
    with pytest.raises(ValueError, match="must specify at least one language"):
        RepoParser(languages=[])
        
def test_parser_non_python_file(tmp_path):
    # Arrange
    md_file = tmp_path / "notes.md"
    md_file.write_text("# Title\nSome text.")
    loader = RepoLoader(include_globs=["*.md"])
    snapshot = loader.run(tmp_path)
    parser = RepoParser(languages=["markdown"])

    # Act
    output = parser.run(snapshot)

    # Assert
    for mod in output.modules:
        assert mod.language == "markdown" or mod.language is None
        assert mod.symbols == ["symbol1", "symbol2"]
        assert mod.dependencies == ["dependency1", "dependency2"]
        
# ============================================================================
# Docstring Extraction Tests
# ============================================================================
        
def test_parser_docstring_extraction(tmp_path):
    # Arrange
    doc_file = tmp_path / "doc.py"
    doc_file.write_text('"""This is a docstring."""\ndef foo(): pass')
    loader = RepoLoader(include_globs=["*.py"])
    snapshot = loader.run(tmp_path)
    parser = RepoParser(languages=["python"])

    # Act
    output = parser.run(snapshot)

    # Assert
    mod = output.modules[0]
    assert mod.docstring == "This is a docstring."
    
# ============================================================================
# Non-Python Language Tests
# ============================================================================
    
def test_parser_non_python_uses_placeholder(tmp_path):
    """Test parser uses placeholder extraction for non-Python files."""
    # Arrange
    md_file = tmp_path / "notes.md"
    md_file.write_text("# Title\nSome text.")
    loader = RepoLoader(include_globs=["*.md"])
    snapshot = loader.run(tmp_path)
    parser = RepoParser(languages=["markdown"])

    # Act
    output = parser.run(snapshot)

    # Assert
    assert len(output.modules) == 1
    mod = output.modules[0]
    assert mod.language == "markdown" or mod.language is None
    assert mod.symbols == ["symbol1", "symbol2"]  # Placeholder
    assert mod.dependencies == ["dependency1", "dependency2"]  # Placeholder
    
# ============================================================================
# Symbol Extraction Tests
# ============================================================================

# ============================================================================
# Dependency Extraction Tests
# ============================================================================

@pytest.mark.parametrize(
    "file_content, expected_dependencies",
    [
        ("import os", ["os"]),
        ("import sys, os", ["sys", "os"]),
        ("from pathlib import Path", ["pathlib"]),
        ("from os.path import join", ["os.path"]),
        ("from . import utils", [None]),  # Relative import without module
        ("import os\nfrom sys import argv", ["os", "sys"]),
        ("", []),  # No imports
    ],
)
def test_parser_dependency_extraction(tmp_path, file_content, expected_dependencies, python_parser):
    """Test extraction of various import patterns."""
    # Arrange
    import_file = tmp_path / "imports.py"
    import_file.write_text(file_content)
    loader = RepoLoader(include_globs=["*.py"])
    snapshot = loader.run(tmp_path)

    # Act
    output = python_parser.run(snapshot)

    # Assert
    assert len(output.modules) == 1
    # Filter out None values for relative imports
    actual_deps = [d for d in output.modules[0].dependencies if d is not None]
    assert set(actual_deps) == set(expected_dependencies)

# ============================================================================
# Edge Cases Tests
# ============================================================================

# ============================================================================
# Initialization Tests
# ============================================================================

# ============================================================================
# Output Format Tests
# ============================================================================

# ============================================================================
# Integration Tests
# ============================================================================

