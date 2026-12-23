"""Swappable OpenAI-compatible LLM client for Groq (primary) and Ollama (local).

Routes all API calls through a single OpenAI-compatible interface so experiments
can switch providers without changing calling code. Reads secrets strictly from
environment variables (never hardcodes API keys).
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

SUPPORTED_PROVIDERS = ("groq", "ollama")

PROVIDER_DEFAULTS: dict[str, dict[str, Any]] = {
    "groq": {
        "model": "openai/gpt-oss-20b",
        "base_url": "https://api.groq.com/openai/v1",
        "temperature": 0.0,
        "reasoning_effort": "low",
        "api_key_env": "GROQ_API_KEY",
    },
    "ollama": {
        "model": "qwen2.5:3b",
        "base_url": "http://localhost:11434/v1",
        "temperature": 0.0,
        "reasoning_effort": None,
        "api_key_env": None,
    },
}


@dataclass(frozen=True)
class LLMConfig:
    """Configuration for an OpenAI-compatible chat completion client."""

    provider: str = "groq"
    model: str | None = None
    base_url: str | None = None
    temperature: float | None = None
    reasoning_effort: str | None = None
    api_key_env: str | None = None
    timeout: float = 60.0

    def __post_init__(self) -> None:
        normalized_provider = self.provider.strip().lower()
        if normalized_provider not in PROVIDER_DEFAULTS:
            raise ValueError(
                f"Unsupported provider {self.provider!r}. "
                f"Expected one of {SUPPORTED_PROVIDERS}."
            )
        defaults = PROVIDER_DEFAULTS[normalized_provider]

        object.__setattr__(self, "provider", normalized_provider)
        if self.model is None:
            object.__setattr__(self, "model", defaults["model"])
        if self.base_url is None:
            object.__setattr__(self, "base_url", defaults["base_url"])
        if self.temperature is None:
            object.__setattr__(self, "temperature", defaults["temperature"])
        if self.reasoning_effort is None and defaults["reasoning_effort"] is not None:
            object.__setattr__(self, "reasoning_effort", defaults["reasoning_effort"])
        if self.api_key_env is None and defaults["api_key_env"] is not None:
            object.__setattr__(self, "api_key_env", defaults["api_key_env"])


def resolve_api_key(
    config: LLMConfig,
    env: Mapping[str, str] | None = None,
) -> str:
    """Resolve the API key for the configured provider from environment variables."""
    if config.provider == "ollama":
        return "ollama"

    source = os.environ if env is None else env
    env_var = config.api_key_env or "GROQ_API_KEY"
    api_key = source.get(env_var, "").strip()
    if not api_key:
        raise ValueError(
            f"Missing required environment variable '{env_var}' for provider "
            f"'{config.provider}'. Set it in your shell or local .env file."
        )
    return api_key


def build_client(
    config: LLMConfig | None = None,
    *,
    provider: str = "groq",
    env: Mapping[str, str] | None = None,
    client_cls: Any = None,
) -> Any:
    """Create an OpenAI-compatible client configured for Groq or Ollama.

    Imports ``openai.OpenAI`` lazily unless ``client_cls`` is passed in, so
    offline unit tests can exercise configuration logic without network calls.
    """
    cfg = config or LLMConfig(provider=provider)
    api_key = resolve_api_key(cfg, env=env)

    if client_cls is None:
        try:
            from openai import OpenAI  # type: ignore[import-not-found]
        except ImportError as exc:
            raise ImportError(
                "The 'openai' package is required to call live endpoints. "
                "Install dependencies with: pip install -r requirements.txt"
            ) from exc
        client_cls = OpenAI

    return client_cls(
        api_key=api_key,
        base_url=cfg.base_url,
        timeout=cfg.timeout,
    )


def build_completion_kwargs(
    messages: Sequence[dict[str, Any]],
    config: LLMConfig,
    *,
    response_format: dict[str, Any] | None = None,
    tools: Sequence[dict[str, Any]] | None = None,
    tool_choice: str | dict[str, Any] | None = None,
    extra_kwargs: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Build keyword arguments for ``client.chat.completions.create``."""
    kwargs: dict[str, Any] = {
        "model": config.model,
        "messages": list(messages),
        "temperature": config.temperature,
    }
    if config.reasoning_effort is not None and config.provider == "groq":
        kwargs["reasoning_effort"] = config.reasoning_effort
    if response_format is not None:
        kwargs["response_format"] = response_format
    if tools is not None:
        kwargs["tools"] = list(tools)
    if tool_choice is not None:
        kwargs["tool_choice"] = tool_choice
    if extra_kwargs:
        kwargs.update(extra_kwargs)
    return kwargs


def chat_completion(
    messages: Sequence[dict[str, Any]],
    *,
    config: LLMConfig | None = None,
    provider: str = "groq",
    client: Any = None,
    response_format: dict[str, Any] | None = None,
    tools: Sequence[dict[str, Any]] | None = None,
    tool_choice: str | dict[str, Any] | None = None,
    extra_kwargs: Mapping[str, Any] | None = None,
) -> Any:
    """Send a chat completion request through a swappable OpenAI-compatible client."""
    cfg = config or LLMConfig(provider=provider)
    active_client = client if client is not None else build_client(cfg)
    kwargs = build_completion_kwargs(
        messages,
        cfg,
        response_format=response_format,
        tools=tools,
        tool_choice=tool_choice,
        extra_kwargs=extra_kwargs,
    )
    return active_client.chat.completions.create(**kwargs)
