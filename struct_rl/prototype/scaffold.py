"""Build scaffolds from prototypes to guide generation."""

from __future__ import annotations

from dataclasses import dataclass

from .bank import Prototype


@dataclass
class Scaffold:
    """Representation of a prototype-derived scaffold."""

    prototype_id: str
    slots: tuple[str, ...]


class ScaffoldBuilder:
    """Turn prototypes into scaffolds that can seed prompts."""

    def build(self, prototype: Prototype) -> Scaffold:
        """Create a scaffold from a single prototype."""

        raise NotImplementedError("ScaffoldBuilder.build is pending implementation")
