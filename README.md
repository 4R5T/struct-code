## Features

*   **Static Graph Extraction**: Parses Python repositories into a queryable graph of files, classes, functions, and their dependencies (calls, imports, inheritance) without requiring runtime execution.
*   **Structural Peer Matching**: Identifies "peer chains" ($ℬ'_{in} \rightarrow \u2138' \rightarrow \u212C'_{out}$) that structurally mirror a target chain ($ℬ_{in} \rightarrow \u2138 \rightarrow \u212C_{out}$), enabling few-shot prompting even when naming conventions differ.
*   **StructBLEU Metric**: A custom structural similarity metric that evaluates generated code based on Data Flow, Control Flow, API Usage, and Topology, overcoming the limitations of n-gram based metrics like CodeBLEU.
*   **Multi-Provider Support**: Seamlessly switch between OpenAI, Anthropic, Gemini, xAI, DeepSeek, and local HuggingFace/Unsloth models.

## Installation

### Option A: Local Models (GPU Required)
For running local models (e.g., `Qwen2.5-Coder-7B`, `Llama-3.1-8B`) with GPU acceleration via Unsloth.

```bash
bash enviro.sh
```
*Note: This script installs `unsloth`, `transformers`, and other heavy dependencies. It assumes you have CUDA drivers installed.*

### Option B: Remote APIs Only (Lightweight)
If you only plan to use remote providers (OpenAI, Claude, etc.), you can use Poetry for a lighter environment.

```bash
poetry install
```

## Usage

### Run a Single Experiment
Use `examples/run_experiment.py` to run the pipeline on a single repository.

**Using OpenAI (GPT-4o):**
```bash
export OPENAI_API_KEY="sk-..."
python examples/run_experiment.py \
    --repo-url "https://github.com/psf/requests.git" \
    --provider openai \
    --model gpt-4o-mini \
    --limit 5
```

**Using Local Model (Qwen-Coder-7B):**
```bash
python examples/run_experiment.py \
    --repo-url "https://github.com/psf/requests.git" \
    --provider local \
    --model qwen-coder-7b \
    --limit 5
```

## Project Structure

*   `struct_code/`: Core library package.
    *   `graph/`: Static analysis (Parser, Builder, Graph definitions).
    *   `models/`: Experiment logic and Candidate Mining.
    *   `utils/`: LLM clients (`llm.py`) and Scoring metrics (`score.py`).
*   `examples/`: CLI entry points (`run_experiment.py`).
*   `scripts/`: Automation scripts for batch processing.
*   `paper/`: LaTeX source for the associated research paper.
*   `experiment_output/`: Generated artifacts (candidates, results).

