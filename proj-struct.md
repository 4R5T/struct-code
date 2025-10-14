STRUCT-RL/
├── README.md                       # Main project documentation and usage guide
├── pyproject.toml                  # Python project metadata and dependencies
│
├── examples/                       # Example scripts demonstrating core features
│   ├── mvp_minimal.py              # Minimal end-to-end example (graph → prototype → RL)
│   └── evaluator.py                # Evaluation helper for structure and reward metrics
│
├── scripts/                        # Shell scripts for running training/evaluation experiments
│   ├── train_ppo.sh                # Run PPO training with automatic graph/prototype building
│   ├── train_ablation.sh           # Run ablation experiments with different configs
│   ├── eval_struct.sh              # Batch evaluation of structure and similarity scores
│   ├── build_all.sh                # One-click: build graphs + train prototype banks
│   └── debug_run.sh                # Quick lightweight debugging run (small repo + few steps)
│
└── struct_rl/                      # Main Python package
    ├── __init__.py
    │
    ├── graph/                      # Handles code parsing and graph construction
    │   ├── __init__.py
    │   ├── repo_loader.py          # Loads source repository and filters valid files
    │   ├── parser.py               # Parses code into syntax/semantic IR (imports, calls, defs)
    │   ├── builder.py              # Builds heterogeneous graph and computes complexity metrics
    │   └── update.py               # Incrementally updates local k-hop subgraph after a patch
    │
    ├── models/                     # Encoding, similarity, and scoring modules
    │   ├── __init__.py
    │   ├── wl_encoder.py           # WL (Weisfeiler-Lehman) + MLP structural encoder
    │   ├── gnn_encoder.py          # Optional GNN-based encoder (GraphSAGE / R-GCN)
    │   ├── similarity.py           # Structural similarity + combined reward R = α·sim − λ·C − μ·P
    │   ├── complexity.py           # Complexity penalty: cyclomatic, fan-out, dependency entropy
    │   └── violations.py           # Violation penalty: unresolved symbols, circular deps, hierarchy
    │
    ├── prototype/                  # Structural prototype learning and scaffolding
    │   ├── __init__.py
    │   ├── bank.py                 # Builds and queries prototype bank (KMeans / HDBSCAN)
    │   └── scaffold.py             # Converts prototype patterns into structural scaffolds/templates
    │
    ├── utils/                      # General-purpose utility and generation tools
    │   ├── __init__.py
    │   ├── prompt.py               # Builds generation prompts using anchor + prototype scaffold
    │   ├── constrained.py          # Constrained decoding / postprocessing for valid code
    │   ├── llm_backend.py          # Unified interface for local/API-based LLM generation
    │   ├── apply_patch.py          # Applies and validates generated patches safely
    │   └── diff_utils.py           # Computes diff statistics and edit scope
    │
    ├── prompts/                    # Configuration and prompt templates
    │   ├── graph.yaml              # Graph construction settings (languages, k-hop radius, etc.)
    │   ├── models.yaml             # Model configs and reward coefficients (α, λ, μ)
    │   ├── prototype.yaml          # Prototype clustering and sampling settings
    │   ├── gen.yaml                # Generation configs (LLM backend, K candidates, constraints)
    │   └── prompt_templates.md     # Example textual/code prompts for LLM guidance
    │
    ├── pipeline/                   # Modular Python pipelines for data flow and evaluation
    │   ├── __init__.py
    │   ├── build_graph.py          # CLI: parse repo → build + save graph cache
    │   ├── build_prototypes.py     # CLI: train/update prototype bank from cached graphs
    │   ├── generate_once.py        # CLI: single run — retrieve prototype, generate K candidates, score
    │   └── batch_eval.py           # CLI: batch evaluation across multiple repos/anchors
    │
    ├── repo_graph_env.py           # RL environment (state=graph, reward=structural score)
    └── train_ppo.py                # PPO training entry — ensures graph/prototypes exist, then trains
