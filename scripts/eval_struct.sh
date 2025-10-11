#!/usr/bin/env bash
set -euo pipefail

python -m struct_rl.pipeline.batch_eval "$@"
