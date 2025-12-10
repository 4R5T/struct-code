#!/bin/bash

# Define the models to run (in order)
MODELS=(
    "qwen-coder-3b"
    "qwen-coder-7b"
    "deepseek-coder-7b"
    "llama-coder-8b"
)

# Base script path (reusing run_batch.sh directly)
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
RUN_BATCH_SCRIPT="$SCRIPT_DIR/run_batch.sh"

# Ensure log directory exists
mkdir -p logs

echo "========================================================"
echo "Starting Sequential Local Model Experiments"
echo "Models: ${MODELS[*]}"
echo "========================================================"

for model in "${MODELS[@]}"; do
    LOG_FILE="logs/run_${model}.log"
    echo ">>> [$(date)] Starting experiment for $model..."
    echo ">>> Logging to $LOG_FILE"
    
    # Execute run_batch.sh with "local" provider and the current model
    # Passing arguments directly to run_batch.sh instead of using intermediate scripts
    bash "$RUN_BATCH_SCRIPT" local "$model" > "$LOG_FILE" 2>&1
    
    if [ $? -eq 0 ]; then
        echo ">>> [$(date)] Finished $model successfully."
    else
        echo ">>> [$(date)] Error running $model. Check $LOG_FILE for details."
    fi
    
    echo "--------------------------------------------------------"
done

echo "All experiments completed."
