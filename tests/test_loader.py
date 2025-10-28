from pathlib import Path
from struct_rl.graph.loader import RepoLoader, FileRecord
import pytest

@pytest.mark.parametrize(
    "repo_path, expected_files, expected_langs",
    [
        # Test case for test_repo1
        (
            Path("data/test_repo1"),
            {"a.py", "b.ts", "pkg/c.py"},
            {"a.py": "python", "b.ts": "typescript", "pkg/c.py": "python", "notes.md": None},
        ),
        # Test case for test_repo2
        (
            Path("data/test_repo2"),
            {"a.py", "pkg/npkg/b.ts", "pkg/c.py"},
            {"a.py": "python", "pkg/npkg/b.ts": "typescript", "pkg/c.py": "python", "notes.md": None},
        ),
    ],
)
def test_iter_files_with_include_and_exclude_patterns(repo_path, expected_files, expected_langs) -> None:
    # Arrange
    loader = RepoLoader(include_globs=["**/*.py", "**/*.ts"], exclude_globs=["**/.git/**"])

    # Act
    files = list(loader.iter_files(repo_path))

    # Assert
    rels = {f.relpath.as_posix() for f in files}
    assert rels == expected_files

    # Sanity: required fields and types
    assert all(isinstance(f, FileRecord) for f in files), "All items should be FileRecord instances"
    assert all(isinstance(f.path, Path) and f.path.is_file() for f in files), "All paths should be valid files"
    assert all(isinstance(f.relpath, Path) for f in files), "All relative paths should be Path objects"

    # Language guesses for known extensions
    langs = {f.relpath.as_posix(): f.lang for f in files}
    for relpath, lang in expected_langs.items():
        assert langs.get(relpath) == lang, f"Expected '{relpath}' to be identified as {lang}"
        
@pytest.mark.parametrize("repo_path", [Path("data/empty_repo")])
def test_empty_directory(repo_path) -> None:
    loader = RepoLoader()
    files = list(loader.iter_files(repo_path))
    assert len(files) == 0, "Expected no files in an empty directory"
    
def test_nonexistent_directory() -> None:
    loader = RepoLoader()
    with pytest.raises(ValueError, match="is not a directory"):
        list(loader.iter_files(Path("data/nonexistent_repo")))
        
# @pytest.mark.parametrize("repo_path, expected_files", [
#     (Path("data/test_repo_with_hidden"), {"visible.py"}),
# ])
# def test_hidden_files_and_directories(repo_path, expected_files) -> None:
#     loader = RepoLoader()
#     files = list(loader.iter_files(repo_path))
#     rels = {f.relpath.as_posix() for f in files}
#     assert rels == expected_files
        
# @pytest.mark.parametrize("repo_path, max_file_bytes, expected_files", [
#     (Path("data/test_repo1"), 10, {"a.py"}),  # Only small files
# ])
# def test_max_file_size(repo_path, max_file_bytes, expected_files) -> None:
#     loader = RepoLoader(max_file_bytes=max_file_bytes)
#     files = list(loader.iter_files(repo_path))
#     rels = {f.relpath.as_posix() for f in files}
#     assert rels == expected_files