#!/bin/bash

# Usage: bash scripts/run_batch.sh [provider] [model]
# Example: bash scripts/run_batch.sh local qwen-coder-7b

PROVIDER=${1:-openai}
MODEL=${2:-gpt-4o-mini}
LIMIT=10  # Analyze top 10 candidates per repo

# List of Repos to experiment on
REPOS=(
    "https://github.com/psf/requests.git"
    "https://github.com/pallets/flask.git"
    "https://github.com/django/django.git"
    "https://github.com/scikit-learn/scikit-learn.git"
    "https://github.com/keras-team/keras.git"
)

# Get script location
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
PYTHON_SCRIPT="$PROJECT_ROOT/examples/run_experiment.py"

echo "========================================================"
echo "Starting Batch Experiment"
echo "Provider: $PROVIDER"
echo "Model:    $MODEL"
echo "Limit:    $LIMIT candidates per repo"
echo "========================================================"

for repo in "${REPOS[@]}"; do
    # Extract repo name (e.g., django)
    NAME=$(basename "$repo" .git)
    
    # Construct model-specific output directory
    REPO_OUTPUT_DIR="experiment_output/$MODEL/$NAME"

    echo ""
    echo ">>> [Running] $NAME ($repo) with model $MODEL"
    echo ">>> Output will be saved to: $REPO_OUTPUT_DIR"
    
    poetry run python "$PYTHON_SCRIPT" \
        --repo-url "$repo" \
        --output-dir "$REPO_OUTPUT_DIR" \
        --provider "$PROVIDER" \
        --model "$MODEL" \
        --limit "$LIMIT"
        
    echo ">>> [Finished] $NAME. Results saved to $REPO_OUTPUT_DIR/results.json"
done

echo ""
echo "========================================================"
echo "Batch Experiment Complete."
echo "========================================================"
