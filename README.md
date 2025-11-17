# Open-Source Research Project in Python: A Template

[![Python 3.10](https://img.shields.io/badge/python-3.10-blue.svg)](https://www.python.org/downloads/release/python-3109/)
[![pre-commit](https://img.shields.io/badge/pre--commit-enabled-brightgreen?logo=pre-commit&logoColor=white)](https://pre-commit.com/)
`<a href="https://github.com/psf/black"><img alt="Code style: black" src="https://img.shields.io/badge/code%20style-black-000000.svg">``</a>`
[![Checked with mypy](https://www.mypy-lang.org/static/mypy_badge.svg)](https://mypy-lang.org/)
[![bear-ified](https://raw.githubusercontent.com/beartype/beartype-assets/main/badge/bear-ified.svg)](https://beartype.readthedocs.io)
[![Github Action](https://github.com/lwaekfjlk/python-project-template/actions/workflows/pytest.yml/badge.svg?branch=main)]()

> [!NOTE]
> This repo is continuously updating with more tools. Any contribution is welcome.

## ✨ Motivation

- This repo is a research/template project that builds a repository graph, extracts structural prototypes, and (eventually) runs a PPO loop that proposes code patches guided by those prototypes and an LLM backend.

* Main responsibilities are split across:
  * Graph ingestion & representation: loaders, parsers, and graph builders: [struct_rl.graph.loader.RepoLoader](vscode-file://vscode-app/Applications/Visual%20Studio%20Code.app/Contents/Resources/app/out/vs/code/electron-browser/workbench/workbench.html), [struct_rl.graph.parser.RepoParser](vscode-file://vscode-app/Applications/Visual%20Studio%20Code.app/Contents/Resources/app/out/vs/code/electron-browser/workbench/workbench.html), [struct_rl.graph.builder.GraphBuilder](vscode-file://vscode-app/Applications/Visual%20Studio%20Code.app/Contents/Resources/app/out/vs/code/electron-browser/workbench/workbench.html).
  * Prototype bank & scaffolds: [struct_rl.prototype.bank.PrototypeBank](vscode-file://vscode-app/Applications/Visual%20Studio%20Code.app/Contents/Resources/app/out/vs/code/electron-browser/workbench/workbench.html), [struct_rl.prototype.scaffold.ScaffoldBuilder](vscode-file://vscode-app/Applications/Visual%20Studio%20Code.app/Contents/Resources/app/out/vs/code/electron-browser/workbench/workbench.html).
  * Generation pipeline & glue: [struct_rl.pipeline.build_graph.build_graph](vscode-file://vscode-app/Applications/Visual%20Studio%20Code.app/Contents/Resources/app/out/vs/code/electron-browser/workbench/workbench.html), [struct_rl.pipeline.build_prototypes.build_prototypes](vscode-file://vscode-app/Applications/Visual%20Studio%20Code.app/Contents/Resources/app/out/vs/code/electron-browser/workbench/workbench.html), [struct_rl.pipeline.generate_once.generate_once](vscode-file://vscode-app/Applications/Visual%20Studio%20Code.app/Contents/Resources/app/out/vs/code/electron-browser/workbench/workbench.html), [struct_rl.pipeline.batch_evaluate.batch_evaluate](vscode-file://vscode-app/Applications/Visual%20Studio%20Code.app/Contents/Resources/app/out/vs/code/electron-browser/workbench/workbench.html).
  * RL entrypoint: [struct_rl.train_ppo.train_ppo](vscode-file://vscode-app/Applications/Visual%20Studio%20Code.app/Contents/Resources/app/out/vs/code/electron-browser/workbench/workbench.html) (and scripts in scripts/).
  * Utilities for prompts, decoding, patching, diffs: [struct_rl.utils.prompt.PromptBuilder](vscode-file://vscode-app/Applications/Visual%20Studio%20Code.app/Contents/Resources/app/out/vs/code/electron-browser/workbench/workbench.html), [struct_rl.utils.constrained.ConstrainedDecoder](vscode-file://vscode-app/Applications/Visual%20Studio%20Code.app/Contents/Resources/app/out/vs/code/electron-browser/workbench/workbench.html), [struct_rl.utils.apply_patch.PatchApplier](vscode-file://vscode-app/Applications/Visual%20Studio%20Code.app/Contents/Resources/app/out/vs/code/electron-browser/workbench/workbench.html), [struct_rl.utils.diff_utils.compute_diff_stats](vscode-file://vscode-app/Applications/Visual%20Studio%20Code.app/Contents/Resources/app/out/vs/code/electron-browser/workbench/workbench.html).
  * Models and scoring: [struct_rl.models.wl_encoder.WLEncoder](vscode-file://vscode-app/Applications/Visual%20Studio%20Code.app/Contents/Resources/app/out/vs/code/electron-browser/workbench/workbench.html), [struct_rl.models.gnn_encoder.GNNEncoder](vscode-file://vscode-app/Applications/Visual%20Studio%20Code.app/Contents/Resources/app/out/vs/code/electron-browser/workbench/workbench.html), [struct_rl.models.similarity.SimilarityScorer](vscode-file://vscode-app/Applications/Visual%20Studio%20Code.app/Contents/Resources/app/out/vs/code/electron-browser/workbench/workbench.html).
* Where to start (recommended minimal, incremental plan)
  1. Run the test suite and verify current status
     * Install deps & run tests (project uses Poetry): see [pyproject.toml](vscode-file://vscode-app/Applications/Visual%20Studio%20Code.app/Contents/Resources/app/out/vs/code/electron-browser/workbench/workbench.html).
       * Local quick: python -m pip install -r `<dev deps>` or use poetry: curl -sSL [https://install.python-poetry.org](vscode-file://vscode-app/Applications/Visual%20Studio%20Code.app/Contents/Resources/app/out/vs/code/electron-browser/workbench/workbench.html) | python3; then run `poetry install --all-extras` and `poetry run pytest`.
     * There is a minimal test: [test_init.py](vscode-file://vscode-app/Applications/Visual%20Studio%20Code.app/Contents/Resources/app/out/vs/code/electron-browser/workbench/workbench.html) — run it to confirm test harness works.
  2. Implement the graph ingestion pipeline (highest leverage)
     * Implement `struct_rl.graph.loader.RepoLoader.run` / `iter_files` to produce snapshots of repo files.
     * Implement `struct_rl.graph.parser.RepoParser.run` / `parse_files` to parse file records into parsed modules.
     * Implement `struct_rl.graph.builder.GraphBuilder.run` & `build_from_modules` to produce a simple graph (nodes/edges/metadata).
     * Why first: graph data is the foundation used by prototype extraction, encoders, and the RL environment. With a basic loader/parser/builder you can exercise pipelines and add small tests.
  3. Add a tiny end-to-end smoke path
     * Wire up [struct_rl.pipeline.build_graph.build_graph](vscode-file://vscode-app/Applications/Visual%20Studio%20Code.app/Contents/Resources/app/out/vs/code/electron-browser/workbench/workbench.html) to call the loader/parser/builder and write a cache artifact.
     * Run the example: [mvp_minimal.py](vscode-file://vscode-app/Applications/Visual%20Studio%20Code.app/Contents/Resources/app/out/vs/code/electron-browser/workbench/workbench.html) to validate the pipeline end-to-end.
  4. Prototype bank + scaffold + prompt pipeline
     * Implement `struct_rl.prototype.bank.PrototypeBank.fit` / `query` with a trivial nearest-neighbor or kmeans placeholder.
     * Implement [struct_rl.prototype.scaffold.ScaffoldBuilder.build](vscode-file://vscode-app/Applications/Visual%20Studio%20Code.app/Contents/Resources/app/out/vs/code/electron-browser/workbench/workbench.html).
     * Implement [struct_rl.utils.prompt.PromptBuilder.build](vscode-file://vscode-app/Applications/Visual%20Studio%20Code.app/Contents/Resources/app/out/vs/code/electron-browser/workbench/workbench.html) and [struct_rl.utils.constrained.ConstrainedDecoder.decode](vscode-file://vscode-app/Applications/Visual%20Studio%20Code.app/Contents/Resources/app/out/vs/code/electron-browser/workbench/workbench.html).
     * Implement [struct_rl.pipeline.generate_once.generate_once](vscode-file://vscode-app/Applications/Visual%20Studio%20Code.app/Contents/Resources/app/out/vs/code/electron-browser/workbench/workbench.html) to run a dummy generation loop using [struct_rl.utils.llm_backend.DummyBackend](vscode-file://vscode-app/Applications/Visual%20Studio%20Code.app/Contents/Resources/app/out/vs/code/electron-browser/workbench/workbench.html).
  5. Patch & diff helpers
     * Implement [struct_rl.utils.diff_utils.compute_diff_stats](vscode-file://vscode-app/Applications/Visual%20Studio%20Code.app/Contents/Resources/app/out/vs/code/electron-browser/workbench/workbench.html) and [struct_rl.utils.apply_patch.PatchApplier.apply](vscode-file://vscode-app/Applications/Visual%20Studio%20Code.app/Contents/Resources/app/out/vs/code/electron-browser/workbench/workbench.html) so you can evaluate and apply candidate patches safely.
  6. Minimal model implementations and environment
     * Add simple deterministic versions of [struct_rl.models.wl_encoder.WLEncoder.encode](vscode-file://vscode-app/Applications/Visual%20Studio%20Code.app/Contents/Resources/app/out/vs/code/electron-browser/workbench/workbench.html) and [struct_rl.models.gnn_encoder.GNNEncoder.encode](vscode-file://vscode-app/Applications/Visual%20Studio%20Code.app/Contents/Resources/app/out/vs/code/electron-browser/workbench/workbench.html) that return small embeddings (e.g., hash-based / fixed-length vectors).
     * Implement `struct_rl.repo_graph_env.RepoGraphEnv.reset` / `step` for a toy RL loop.

## 🔨 Continuous Integration (CI) Workflow

Here's a clearer and more straightforward guideline of the steps for working with your codebase. If working in a small group or working on a simple project, some of the steps can be skipped.

1. **Create Issue**

   Before starting, open a new issue in the repository detailing what you plan to implement. Assign the issue to yourself.
2. **Sync Repo**

   Update your local repository to match the latest version of the remote repository.
3. **Create Branch**

   Create a new branch for your task. Name it appropriately based on the type of task, such as `feature/feature-name`, `bug/bug-name`, or `exp/exp-name`.
4. **Implement Code**

   Work on your task and make necessary changes to the codebase.
5. **Test Locally**

   Run tests using tools like mypy, pytest, and pre-commit. Ensure all tests pass before proceeding.
6. **Change Commit**

   Add and commit your changes to the branch, then push the branch to the repository.
7. **Create PR**

   Open a Pull Request (PR) for the branch you've pushed.
8. **Link PR to Issue**

   In your PR, include "Closes #ISSUE_NUM" to link it to the original issue.
9. **Pass Continuous Integration**

   Ensure all GitHub Actions checks pass. If they fail, revise your code based on the errors reported.
10. **Review PR Checklist**

    Verify that all items in the PR checklist are completed, such as updating documentation or adding package requirements.
11. **Ask for Code Review**

    Invite a colleague to review your PR. One approved, Use the "Squash and Merge" option to merge your PR, ensuring a clean commit history.
12. **Troubleshooting**

    If you break down the commit history or main branch, contact the repository owner for assistance with `rebase` or other needed actions.

## 💼 Template Structure

The current project template supports the final package release of our codebase.

```
Template/
│
├── .github/                  # Contains GitHub related files like workflows
├── docs/                     # Documentation for the project
├── src/                      # Main package directory
├── stubs/                    # Type stubs for static typing (for mypy strict mode)
├── tests/                    # Test scripts and resources
│
├── .gitignore                # Specifies untracked files to ignore
├── .pre-commit-config.yaml   # Configurations for pre-commit hooks
├── poetry.lock               # Lock file generated by poetry for dependencies
├── pyproject.toml            # Project metadata and tool configurations
```

## ❓ Issue & Pull Request

An issue typically describes a new feature (`feature`), fixing an old bug (`bug`), launching a group of experiments (`exp`), or refactoring part of the code (`refactor`). Using different issue templates for different issues.

A PR typically implements the content mentioned in one issue.

Notice about the development:

1. When creating an issue, assign the responsible member for fixing that if possible
2. When creating a PR, make sure you uses `feature/feature-name`, `bug/bug-name`, `exp/exp-name` for its branch
3. When finishing one PR, make sure all the github action is passed and all the checks are done.
4. When merging one PR, make sure using `squash and merge` instead of `merge a pull request`.
5. Avoid making any direct commit to the `main` branch and try to avoid any `--force` push to any branch unless you are pretty sure about that.

## 👷 Type Checking

- Tools

  - static type checking (`mypy`)
  - dynamic type checking (`beartype`)
- Guidelines

  - Run `mypy --strict ./` under the root of the current repo to test the static type.

## 🏅️ Unit Testing

- Tools

  - testing code components based on testing function (`pytest`)
- Guidelines

  - Run `pytest` under the root of the current repo to check unit test results.

## 🧐 Code Spell Checking

- Tools

  - code spell checking (`codespell`)
- Guidelines

  - Commonly need to ignore part of the files in the repository like `/data`.

## 🪝 Pre-commit Hook

- Tools

  - code formatting (`prettier`)
  - import package sorting (`isort`)
  - ipynb output clear (`nbstripout`)
  - code bug checking (`ruff`)
- Guidelines

  - Run `python -m pip install pre-commit` to install `pre-commit`
  - Run `pre-commit install` to allow hooking pre-commit with any `git commit` commands.

## 🧑‍💼 Dependency Management

- Tools

  - We utilize `poetry` to support the dependency requirements. Dependency for different usage of the repo can be defined separately in `pyproject.toml`.
- Guidelines

  - Run `pip install poetry` to finish the installation of poetry.
  - Create `conda environment` with a specified Python version
  - Run `poetry install` to install required dependencies.

## ❤️ Contribution

I welcome all kinds of contributions, e.g. adding more tools, better practices, and discussion on trade-offs.
