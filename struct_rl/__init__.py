"""Struct-RL package exposing public entry points."""

from importlib import metadata

__all__ = [
    "__version__",
]

try:
    __version__ = metadata.version("struct-rl")
except metadata.PackageNotFoundError:  # pragma: no cover - package not installed
    __version__ = "0.0.0"
