"Unified interface for interacting with LLM providers (Remote & Local)."

from __future__ import annotations

import logging
import os
from abc import ABC, abstractmethod
from pathlib import Path

import yaml

logger = logging.getLogger(__name__)

# ============================================================================
# Base Protocol
# ============================================================================


class LLMCaller(ABC):
    """Abstract base class for LLM interactions."""

    @abstractmethod
    def generate(self, prompt: str, **kwargs) -> str:
        """Generate text from a prompt."""
        pass


# ============================================================================
# Remote Caller (OpenAI, Anthropic, Gemini, xAI)
# ============================================================================


class RemoteCaller(LLMCaller):
    """Unified caller for remote APIs."""

    PROVIDERS = {
        "openai": "openai",
        "xai": "openai",  # xAI is OpenAI-compatible
        "deepseek": "openai",  # DeepSeek is OpenAI-compatible
        "anthropic": "anthropic",
        "gemini": "google",
    }

    def __init__(
        self,
        provider: str,
        model_name: str,
        api_key: str | None = None,
        base_url: str | None = None,
    ) -> None:
        self.provider = provider.lower()
        self.model_name = model_name
        self.api_key = api_key
        self.base_url = base_url
        self._client = None

        if self.provider not in self.PROVIDERS:
            raise ValueError(
                f"Unsupported provider: {self.provider}. Supported: {list(self.PROVIDERS.keys())}"
            )

    def _get_api_key(self, env_var: str) -> str:
        key = self.api_key or os.getenv(env_var)
        if not key:
            raise RuntimeError(f"Missing API key. Pass it explicitly or set {env_var}.")
        return key

    def _ensure_client(self) -> None:
        if self._client is not None:
            return

        if self.PROVIDERS[self.provider] == "openai":
            # OpenAI, xAI, DeepSeek
            try:
                from openai import OpenAI
            except ImportError:
                raise ImportError("Please install 'openai' package: pip install openai")

            if self.provider == "xai":
                self.base_url = self.base_url or "https://api.x.ai/v1"
                api_key = self._get_api_key("XAI_API_KEY")
            elif self.provider == "deepseek":
                self.base_url = self.base_url or "https://api.deepseek.com"
                api_key = self._get_api_key("DEEPSEEK_API_KEY")
            else:  # standard OpenAI
                api_key = self._get_api_key("OPENAI_API_KEY")

            self._client = OpenAI(api_key=api_key, base_url=self.base_url)

        elif self.provider == "anthropic":
            try:
                from anthropic import Anthropic
            except ImportError:
                raise ImportError(
                    "Please install 'anthropic' package: pip install anthropic"
                )

            api_key = self._get_api_key("ANTHROPIC_API_KEY")
            self._client = Anthropic(api_key=api_key)

        elif self.provider == "gemini":
            try:
                import google.generativeai as genai
            except ImportError:
                raise ImportError(
                    "Please install 'google-generativeai' package: pip install google-generativeai"
                )

            api_key = self._get_api_key("GEMINI_API_KEY")
            genai.configure(api_key=api_key)
            self._client = genai.GenerativeModel(self.model_name)

    def generate(self, prompt: str, **kwargs) -> str:
        self._ensure_client()
        temperature = kwargs.get("temperature", 0.2)

        try:
            if self.PROVIDERS[self.provider] == "openai":
                response = self._client.chat.completions.create(
                    model=self.model_name,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=temperature,
                )
                return response.choices[0].message.content or ""

            elif self.provider == "anthropic":
                response = self._client.messages.create(
                    model=self.model_name,
                    max_tokens=kwargs.get("max_tokens", 4096),
                    temperature=temperature,
                    messages=[{"role": "user", "content": prompt}],
                )
                return response.content[0].text

            elif self.provider == "gemini":
                response = self._client.generate_content(
                    prompt, generation_config={"temperature": temperature}
                )
                return response.text

        except Exception as e:
            logger.error(
                f"Generation failed with {self.provider}/{self.model_name}: {e}"
            )
            raise e
        return ""


# ============================================================================
# Local Caller (Unsloth)
# ============================================================================


class LocalUnslothCaller(LLMCaller):
    """Local inference using Unsloth (FastLanguageModel)."""

    # Pre-verified coder models (4-bit quantized usually available via unsloth)
    MODEL_ALIASES = {
        "qwen-coder-7b": "unsloth/Qwen2.5-Coder-7B-Instruct",
        "qwen-coder-3b": "unsloth/Qwen2.5-Coder-3B-Instruct",
        "llama-coder-8b": "unsloth/Llama-3.1-8B-Instruct",  # Good generalist, usable for code
        "deepseek-coder-7b": "unsloth/DeepSeek-Coder-V2-Lite-Instruct",
    }

    def __init__(
        self,
        model_name: str,
        max_seq_length: int = 4096,
        load_in_4bit: bool = True,
    ) -> None:
        self.model_name = self.MODEL_ALIASES.get(model_name, model_name)
        self.max_seq_length = max_seq_length
        self.load_in_4bit = load_in_4bit
        self.model = None
        self.tokenizer = None

    def _ensure_loaded(self) -> None:
        if self.model is not None:
            return

        try:
            from unsloth import FastLanguageModel
        except ImportError:
            raise ImportError(
                "Unsloth is not installed. Please install it with GPU support: "
                'pip install "unsloth[colab-new] @ git+https://github.com/unslothai/unsloth.git"'
            )

        logger.info(
            f"Loading local model: {self.model_name} (4bit={self.load_in_4bit})..."
        )

        self.model, self.tokenizer = FastLanguageModel.from_pretrained(
            model_name=self.model_name,
            max_seq_length=self.max_seq_length,
            dtype=None,  # Auto detection
            load_in_4bit=self.load_in_4bit,
        )
        FastLanguageModel.for_inference(self.model)
        logger.info("Model loaded successfully.")

    def generate(self, prompt: str, **kwargs) -> str:
        self._ensure_loaded()
        temperature = kwargs.get("temperature", 0.2)

        # Format prompt using tokenizer's chat template if available
        # But StructRL prompts are raw text usually. Let's assume raw text generation or simple instruction formatting.
        # For Chat models, applying chat template is safer.

        messages = [{"role": "user", "content": prompt}]
        inputs = self.tokenizer.apply_chat_template(
            messages,
            tokenize=True,
            add_generation_prompt=True,
            return_tensors="pt",
        ).to("cuda")

        outputs = self.model.generate(
            input_ids=inputs,
            max_new_tokens=kwargs.get("max_new_tokens", 2048),
            temperature=temperature,
            do_sample=(temperature > 0),
            use_cache=True,
        )

        # Decode only new tokens
        generated_ids = outputs[0][inputs.shape[-1] :]
        return self.tokenizer.decode(generated_ids, skip_special_tokens=True)


# ============================================================================
# Experiment Client
# ============================================================================


class ExperimentLLMClient:
    """Client for running experiments with LLM generation."""

    def __init__(self, prompt_path: str | None = None, caller: LLMCaller | None = None):
        if prompt_path is None:
            base_dir = Path(__file__).parent.parent
            prompt_path = str(base_dir / "prompts" / "experiment.yaml")

        self.prompt_path = prompt_path
        self.prompts = self._load_prompts(prompt_path)
        self.caller = caller

        if self.caller is None:
            raise ValueError("No LLMCaller provided to ExperimentLLMClient.")

    def _load_prompts(self, path: str) -> dict[str, str]:
        with open(path) as f:
            return yaml.safe_load(f)

    def generate_function(self, prompt_key: str, context: dict[str, str]) -> str:
        if prompt_key not in self.prompts:
            raise ValueError(
                f"Prompt key '{prompt_key}' not found in {self.prompt_path}"
            )

        template = self.prompts[prompt_key]
        prompt = template.format(**context)

        return self._extract_code(self.caller.generate(prompt))

    def _extract_code(self, text: str) -> str:
        """Extract code from markdown code blocks."""
        if "```python" in text:
            parts = text.split("```python")
            if len(parts) > 1:
                code_part = parts[1].split("```")[0]
                return code_part.strip()
        elif "```" in text:
            parts = text.split("```")
            if len(parts) > 1:
                code_part = parts[1]
                return code_part.strip()
        return text.strip()
