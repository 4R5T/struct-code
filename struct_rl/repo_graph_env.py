"""Gym-style environment exposing the repository graph RL task."""

from __future__ import annotations

from typing import Any, Dict, Tuple

from .graph.builder import RepoGraph


class RepoGraphEnv:
    """Reinforcement learning environment for repository graph optimization."""

    action_space: Any
    observation_space: Any

    def __init__(self, graph: RepoGraph) -> None:
        self._graph = graph
        self.action_space = None
        self.observation_space = None

    def reset(self) -> Dict[str, Any]:
        """Reset the environment and return the initial observation."""

        raise NotImplementedError("RepoGraphEnv.reset is pending implementation")

    def step(self, action: Dict[str, Any]) -> Tuple[Dict[str, Any], float, bool, Dict[str, Any]]:
        """Apply an action and return (state, reward, done, info)."""

        raise NotImplementedError("RepoGraphEnv.step is pending implementation")
