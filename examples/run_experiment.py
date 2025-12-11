#!/usr/bin/env python3
"""CLI entrypoint for running the experiment (examples)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Ensure project root is importable when run as a script.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from struct_code.models.experiment import ExperimentRunner


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run subgraph generation experiment.")
    parser.add_argument("--repo-url", type=str, required=True, help="Git repo URL or local path")
    parser.add_argument("--provider", type=str, default="openai", help="LLM Provider (openai, anthropic, gemini, xai, deepseek, local)")
    parser.add_argument("--model", type=str, default="gpt-4o-mini", help="LLM Model name (or local alias like qwen-coder-7b)")
    parser.add_argument("--api-key", type=str, help="API Key (optional, overrides env var)")
    parser.add_argument("--base-url", type=str, help="Custom API Base URL (optional)")
    parser.add_argument("--output-dir", type=str, default="experiment_output", help="Output directory")
    parser.add_argument("--limit", type=int, default=5, help="Max candidates to evaluate")
    return parser.parse_args()


def main() -> int:
    import logging
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    args = parse_args()
    runner = ExperimentRunner(output_dir=args.output_dir)
    try:
        runner.run(
            repo_url=args.repo_url,
            model_name=args.model,
            provider=args.provider,
            api_key=args.api_key,
            base_url=args.base_url,
            limit=args.limit,
        )
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
