#!/bin/bash

# --- Core ML & Unsloth ---
# Install Unsloth (as per your example)
pip install --upgrade --no-cache-dir --no-deps \
    git+https://github.com/unslothai/unsloth.git \
    git+https://github.com/unslothai/unsloth-zoo.git

# NOTE: PyTorch is skipped as requested (assuming pre-installed)

# Install bitsandbytes and Hugging Face ecosystem
# Using the specific version from your example which is appropriate for the 2025 context
pip install bitsandbytes transformers==4.55.4 accelerate peft trl hf_transfer

# --- LLM Providers ---
# OpenAI (Remote) & xAI / DeepSeek compatible
pip install openai

# Anthropic (Claude)
pip install anthropic

# Google (Gemini)
pip install google-generativeai

# --- Utilities ---
# Required for parsing config files
pip install pyyaml

# --- Evaluation (Optional) ---
# struct-code uses internal AST-based scoring, but these are good to have
pip install sacrebleu bert_score
