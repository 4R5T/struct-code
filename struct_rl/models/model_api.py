"""Lightweight model calling interfaces (remote + local HF)."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Iterable, Protocol

from struct_rl.utils.llm_backend import LLMBackend

logger = logging.getLogger(__name__)


class ModelCaller(Protocol):
    """Unified interface for generation + embedding."""

    def generate(self, prompt: str, **kwargs) -> str: ...

    def embed(self, text: str, **kwargs) -> list[float]: ...


@dataclass
class RemoteLLMCaller:
    """Thin wrapper around an existing LLMBackend (e.g., OpenAI, Claude)."""

    backend: LLMBackend
    model_name: str | None = None  # e.g., "gpt-4.5", "sonnet-4.5", "grok-4"
    temperature: float = 0.2
    top_p: float = 0.9

    def generate(self, prompt: str, **kwargs) -> str:
        temperature = kwargs.get("temperature", self.temperature)
        top_p = kwargs.get("top_p", self.top_p)
        return self.backend.generate([prompt], temperature=temperature, top_p=top_p)[0]

    def embed(self, text: str, **kwargs) -> list[float]:
        # Placeholder deterministic hash for now; swap with a real embedding service when available.
        return _hash_embedding(text, dim=8)


class LocalHFCaller:
    """Local HuggingFace generation for reproducible offline runs."""

    def __init__(
        self,
        model_path: str | None = None,
        *,
        model_alias: str | None = None,
        device_map: str | dict | None = "auto",
        torch_dtype: str | None = "auto",
        load_in_8bit: bool | None = None,
        load_in_4bit: bool | None = None,
        max_new_tokens: int = 256,
        temperature: float = 0.2,
        top_p: float = 0.9,
        trust_remote_code: bool = False,
    ) -> None:
        if not model_path and not model_alias:
            raise ValueError("Provide either model_path or model_alias")

        self.model_path = model_path or self._resolve_alias(model_alias)
        self.device_map = device_map
        self.torch_dtype = torch_dtype
        self.load_in_8bit = load_in_8bit
        self.load_in_4bit = load_in_4bit
        self.max_new_tokens = max_new_tokens
        self.temperature = temperature
        self.top_p = top_p
        self.trust_remote_code = trust_remote_code
        self._generator = None

    def _ensure_loaded(self) -> None:
        if self._generator is not None:
            return
        try:
            from transformers import pipeline
        except Exception as exc:  # pragma: no cover - dependency stub
            raise RuntimeError("transformers is required for LocalHFCaller") from exc

        model_kwargs = {}
        if self.load_in_8bit:
            model_kwargs["load_in_8bit"] = True
        if self.load_in_4bit:
            model_kwargs["load_in_4bit"] = True

        self._generator = pipeline(
            "text-generation",
            model=self.model_path,
            tokenizer=self.model_path,
            device_map=self.device_map,
            torch_dtype=self.torch_dtype,  # type: ignore[arg-type]
            trust_remote_code=self.trust_remote_code,
            model_kwargs=model_kwargs or None,
        )

    def generate(self, prompt: str, **kwargs) -> str:
        self._ensure_loaded()
        max_new_tokens = kwargs.get("max_new_tokens", self.max_new_tokens)
        temperature = kwargs.get("temperature", self.temperature)
        top_p = kwargs.get("top_p", self.top_p)
        outputs = self._generator(  # type: ignore[operator]
            prompt,
            max_new_tokens=max_new_tokens,
            temperature=temperature,
            top_p=top_p,
            do_sample=temperature > 0,
        )
        text: str = outputs[0]["generated_text"]
        if text.startswith(prompt):
            text = text[len(prompt) :].lstrip()
        return text

    def embed(self, text: str, **kwargs) -> list[float]:
        # Placeholder deterministic hash to keep interface usable without a dedicated embedder.
        return _hash_embedding(text, dim=8)

    @staticmethod
    def _resolve_alias(alias: str | None) -> str:
        """Map friendly alias to a HuggingFace model id."""
        if not alias:
            raise ValueError("model_alias is required when model_path is not provided")
        normalized = alias.lower()
        registry = {
            # Qwen coder family
            "qwen2.5-coder-3b": "Qwen/Qwen2.5-Coder-3B",
            "qwen2.5-coder-7b": "Qwen/Qwen2.5-Coder-7B",
            "qwen-coder-7b": "Qwen/Qwen2.5-Coder-7B",
            "qwen-coder-3.5b": "Qwen/Qwen2.5-Coder-3B",
            # Extend with more local coder-capable models as needed
        }
        if normalized not in registry:
            raise ValueError(f"Unknown model_alias {alias!r}; add it to the registry.")
        return registry[normalized]


def _hash_embedding(text: str, dim: int = 8) -> list[float]:
    """Simple deterministic embedding to keep the interface usable in stubs."""
    base = abs(hash(text))
    return [float((base >> (i * 8)) % 9973) / 9973.0 for i in range(dim)]


__all__ = ["ModelCaller", "RemoteLLMCaller", "LocalHFCaller"]
