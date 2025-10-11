#!/usr/bin/env bash
set -euo pipefail

python -m struct_rl.pipeline.generate_once --quick "$@"
