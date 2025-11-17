import dataclasses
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
            {
                "a.py": "python",
                "b.ts": "typescript",
                "pkg/c.py": "python",
                "notes.md": None,
            },
        ),
        # Test case for test_repo2
        (
            Path("data/test_repo2"),
            {"a.py", "pkg/npkg/b.ts", "pkg/c.py"},
            {
                "a.py": "python",
                "pkg/npkg/b.ts": "typescript",
                "pkg/c.py": "python",
                "notes.md": None,
            },
        ),
    ],
)
def test_iter_files_with_include_and_exclude_patterns(
    repo_path, expected_files, expected_langs
) -> None:
    # Arrange
    loader = RepoLoader(
        include_globs=["**/*.py", "**/*.ts"], exclude_globs=["**/.git/**"]
    )

    # Act
    files = list(loader.iter_files(repo_path))

    # Assert
    rels = {f.relpath.as_posix() for f in files}
    assert rels == expected_files

    # Sanity: required fields and types
    assert all(
        isinstance(f, FileRecord) for f in files
    ), "All items should be FileRecord instances"
    assert all(
        isinstance(f.path, Path) and f.path.is_file() for f in files
    ), "All paths should be valid files"
    assert all(
        isinstance(f.relpath, Path) for f in files
    ), "All relative paths should be Path objects"

    # Language guesses for known extensions
    langs = {f.relpath.as_posix(): f.lang for f in files}
    for relpath, lang in expected_langs.items():
        assert (
            langs.get(relpath) == lang
        ), f"Expected '{relpath}' to be identified as {lang}"


@pytest.mark.parametrize("repo_path", [Path("data/empty_repo")])
def test_empty_directory(repo_path) -> None:
    loader = RepoLoader()
    files = list(loader.iter_files(repo_path))
    assert len(files) == 0, "Expected no files in an empty directory"


def test_nonexistent_directory() -> None:
    loader = RepoLoader()
    with pytest.raises(ValueError, match="is not a directory"):
        list(loader.iter_files(Path("data/nonexistent_repo")))


@pytest.mark.parametrize(
    "repo_path, expected_files",
    [
        (Path("data/test_repo_with_hidden"), {"visible.py"}),
    ],
)
def test_hidden_files_and_directories(repo_path, expected_files) -> None:
    loader = RepoLoader()
    files = list(loader.iter_files(repo_path))
    rels = {f.relpath.as_posix() for f in files}
    assert rels == expected_files


@pytest.mark.parametrize(
    "repo_path, max_file_bytes, expected_files",
    [
        (
            Path("data/test_repo1"),
            15,
            {"notes.md", "a.py", "pkg/c.py"},
        ),  # Only small files
    ],
)
def test_max_file_size(repo_path, max_file_bytes, expected_files) -> None:
    loader = RepoLoader(max_file_bytes=max_file_bytes)
    files = list(loader.iter_files(repo_path))
    rels = {f.relpath.as_posix() for f in files}
    assert rels == expected_files


@pytest.mark.parametrize(
    "repo_path, expected_langs",
    [
        (
            Path("data/test_repo_with_unsupported"),
            {
                "unknown.txt": None,
                "file.log": None,
                "file.csv": None,
            },
        ),
    ],
)
def test_unsupported_file_extensions(repo_path, expected_langs) -> None:
    loader = RepoLoader()
    files = list(loader.iter_files(repo_path))
    langs = {f.relpath.as_posix(): f.lang for f in files}
    for relpath, lang in expected_langs.items():
        assert (
            langs.get(relpath) == lang
        ), f"Expected '{relpath}' to have lang={lang}, but got {langs.get(relpath)}"


# def test_permission_issues() -> None:
#     loader = RepoLoader()
#     with pytest.raises(PermissionError):
#         list(loader.iter_files(Path("data/repo_with_permission_issues")))


@pytest.mark.parametrize(
    "repo_path",
    [
        Path("data/test_repo1"),
        Path("/Users/maver/Desktop/Coding Projects/AI/struct-rl/data/test_repo1"),
    ],
)
def test_relative_and_absolute_paths(repo_path) -> None:
    loader = RepoLoader()
    files = list(loader.iter_files(repo_path))
    assert len(files) > 0, "Expected files to be found"


@pytest.mark.parametrize(
    "repo_path, expected_files",
    [
        (Path("data/test_repo1"), {"a.py", "b.ts", "pkg/c.py", "notes.md"}),
    ],
)
def test_empty_include_patterns(repo_path, expected_files) -> None:
    loader = RepoLoader(include_globs=[])
    files = list(loader.iter_files(repo_path))
    rels = {f.relpath.as_posix() for f in files}
    assert rels == expected_files


@pytest.mark.parametrize(
    "repo_path, expected_files",
    [
        (
            Path("data/test_repo_nested"),
            {
                "nested/deep/file.py",
                "nested/deep/file2.ts",
                "nested/deep/level1/file3.py",
                "nested/deep/level1/level2/file4.ts",
                "nested/deep/level1/level2/level3/file5.py",
            },
        ),
    ],
)
def test_deeply_nested_directories(repo_path, expected_files) -> None:
    loader = RepoLoader(include_globs=["**/*.py", "**/*.ts"])
    files = list(loader.iter_files(repo_path))
    rels = {f.relpath.as_posix() for f in files}
    assert rels == expected_files, f"Expected {expected_files}, but got {rels}"


@pytest.mark.parametrize(
    "repo_path, expected_files",
    [
        (Path("data/test_repo_special_chars"), {"file[0].py", "file@2.ts"}),
    ],
)
def test_files_with_special_characters(repo_path, expected_files) -> None:
    loader = RepoLoader(include_globs=["**/*.py", "**/*.ts"])
    files = list(loader.iter_files(repo_path))
    rels = {f.relpath.as_posix() for f in files}
    assert rels == expected_files


@pytest.mark.parametrize(
    "repo_path, expected_files",
    [
        (Path("data/test_repo_non_ascii"), {"文件.py", "archivo.ts"}),
    ],
)
def test_files_with_non_ascii_characters(repo_path, expected_files) -> None:
    loader = RepoLoader(include_globs=["**/*.py", "**/*.ts"])
    files = list(loader.iter_files(repo_path))
    rels = {f.relpath.as_posix() for f in files}
    assert rels == expected_files


# @pytest.mark.parametrize("repo_path, expected_files", [
#     (Path("data/test_repo_case_sensitive"), {"file.PY", "file.ts"}),
# ])
# def test_case_sensitivity(repo_path, expected_files) -> None:
#     loader = RepoLoader(include_globs=["**/*.py", "**/*.ts"])
#     files = list(loader.iter_files(repo_path))
#     rels = {f.relpath.as_posix() for f in files}
#     assert rels == expected_files


# TODO have to manually verify all files are present in test
@pytest.mark.parametrize(
    "repo_path, expected_files",
    [
        (
            Path("data/tiny-scientist-main"),
            {
                "backend/app.py",
                "examples/code.py",
                "examples/demo.py",
                "examples/draw.py",
                "examples/hf_auto_eval.py",
                "examples/latex_compile.py",
                "examples/review.py",
                "examples/search_code.py",
                "examples/search_paper.py",
                "examples/think.py",
                "examples/write.py",
                "tests/test_scientist.py",
                "tiny_scientist/mcp/__init__.py",
                "tiny_scientist/mcp/code_search_server.py",
                "tiny_scientist/mcp/docker_runner_server.py",
                "tiny_scientist/mcp/drawer_server.py",
                "tiny_scientist/mcp/paper_search_server.py",
                "tiny_scientist/utils/__init__.py",
                "tiny_scientist/utils/bib_manager.py",
                "tiny_scientist/utils/error_handler.py",
                "tiny_scientist/utils/input_formatter.py",
                "tiny_scientist/utils/llm.py",
                "tiny_scientist/utils/mcp_client.py",
                "tiny_scientist/utils/output_formatter.py",
                "tiny_scientist/utils/pricing.py",
                "tiny_scientist/utils/water_marker.py",
                "tiny_scientist/__init__.py",
                "tiny_scientist/budget_checker.py",
                "tiny_scientist/coder.py",
                "tiny_scientist/configs.py",
                "tiny_scientist/data.py",
                "tiny_scientist/reviewer.py",
                "tiny_scientist/safety_checker.py",
                "tiny_scientist/scientist.py",
                "tiny_scientist/thinker.py",
                "tiny_scientist/tool.py",
                "tiny_scientist/writer.py",
            },
        ),
    ],
)
def test_x_files(repo_path, expected_files) -> None:
    loader = RepoLoader(include_globs=["**/*.py"], exclude_globs=["**/.git/**"])
    files = list(loader.iter_files(repo_path))
    rels = {f.relpath.as_posix() for f in files}
    print(f"rels: {rels}\n")
    assert rels == expected_files, f"Expected {expected_files}, but got {rels}"

def test_snapshot_creation() -> None:
    repo_path = Path("data/test_repo1")
    loader = RepoLoader(include_globs=["**/*.py", "**/*.ts"], exclude_globs=["**/.git/**"])
    
    # Act
    snapshot = loader.run(repo_path)
    
    # Assert
    assert snapshot.root == repo_path.resolve(), "Snapshot root should match the repo path"
    assert isinstance(snapshot.files, tuple), "Snapshot files should be a tuple"
    assert len(snapshot.files) > 0, "Snapshot should contain files"
    assert all(isinstance(f, FileRecord) for f in snapshot.files), "All files should be FileRecord instances"
    
def test_empty_snapshot() -> None:
    repo_path = Path("data/empty_repo")
    loader = RepoLoader(include_globs=["**/*.py"])
    
    # Act
    snapshot = loader.run(repo_path)
    
    # Assert
    assert snapshot.root == repo_path.resolve(), "Snapshot root should match the repo path"
    assert len(snapshot.files) == 0, "Snapshot should be empty for an empty repo"
    
def test_snapshot_to_json() -> None:
    repo_path = Path("data/test_repo1")
    loader = RepoLoader(include_globs=["**/*.py", "**/*.ts"])
    
    # Act
    snapshot = loader.run(repo_path)
    snapshot_json = snapshot.to_json()
    
    # Assert
    assert isinstance(snapshot_json, dict), "Snapshot JSON should be a dictionary"
    assert snapshot_json["root"] == str(repo_path.resolve()), "Root path should match"
    assert isinstance(snapshot_json["files"], list), "Files should be a list in JSON"
    assert all(isinstance(f, dict) for f in snapshot_json["files"]), "Each file should be a dictionary"
    
def test_snapshot_iteration() -> None:
    repo_path = Path("data/test_repo1")
    loader = RepoLoader(include_globs=["**/*.py", "**/*.ts"])
    
    # Act
    snapshot = loader.run(repo_path)
    files = list(snapshot)
    
    # Assert
    assert files == list(snapshot.files), "Iterating over snapshot should yield the same files"
    
def test_snapshot_length() -> None:
    repo_path = Path("data/test_repo1")
    loader = RepoLoader(include_globs=["**/*.py", "**/*.ts"])
    
    # Act
    snapshot = loader.run(repo_path)
    
    # Assert
    assert len(snapshot) == len(snapshot.files), "Snapshot length should match the number of files"

def test_snapshot_with_mixed_file_types() -> None:
    repo_path = Path("data/test_repo_with_mixed_files")
    loader = RepoLoader(include_globs=["**/*.py", "**/*.ts"], exclude_globs=["**/.git/**"])
    
    # Act
    snapshot = loader.run(repo_path)
    files = {f.relpath.as_posix() for f in snapshot.files}
    
    # Assert
    expected_files = {"a.py", "b.ts", "pkg/c.py"}
    assert files == expected_files, f"Expected {expected_files}, but got {files}"
    
def test_snapshot_immutability() -> None:
    repo_path = Path("data/test_repo1")
    loader = RepoLoader(include_globs=["**/*.py", "**/*.ts"])
    
    # Act
    snapshot = loader.run(repo_path)
    
    # Assert
    with pytest.raises(dataclasses.FrozenInstanceError, match="cannot assign to field"):
        snapshot.files = ()
    