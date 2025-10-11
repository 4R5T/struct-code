#!/usr/bin/env bash
set -euo pipefail

python -m struct_rl.pipeline.build_graph "$@"
python -m struct_rl.pipeline.build_prototypes "$@"
