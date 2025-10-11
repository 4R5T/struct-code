#!/usr/bin/env bash
set -euo pipefail

python -m struct_rl.train_ppo --no-proto "$@"
