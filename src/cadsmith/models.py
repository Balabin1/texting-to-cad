"""Model backends. The agent only needs a callable
``(system_prompt, user_prompt) -> str``; this module ships the default
Anthropic (Claude) and OpenAI backends and leaves everything else to the
caller via ``model_fn``.
"""

from __future__ import annotations

import os
from typing import Callable

ModelFn = Callable[[str, str], str]

DEFAULT_ANTHROPIC_MODEL = "claude-sonnet-4-6"
DEFAULT_OPENAI_MODEL = "gpt-4o-mini"


def anthropic_model_fn(
    model: str = DEFAULT_ANTHROPIC_MODEL,
    *,
    api_key: str | None = None,
    max_tokens: int = 2048,
    temperature: float = 0.0,
) -> ModelFn:
    """Build a model function backed by the Anthropic Messages API.

    Requires the ``anthropic`` package (``pip install cadsmith[anthropic]``)
    and an API key via the ``api_key`` argument or ``ANTHROPIC_API_KEY``.
    """
    try:
        import anthropic
    except ImportError as exc:  # pragma: no cover - depends on optional extra
        raise ImportError(
            "the Anthropic backend needs the 'anthropic' package — "
            "install it with `pip install cadsmith[anthropic]`"
        ) from exc

    key = api_key or os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise RuntimeError(
            "no Anthropic API key found — set ANTHROPIC_API_KEY or pass api_key=..."
        )

    client = anthropic.Anthropic(api_key=key)

    def _call(system_prompt: str, user_prompt: str) -> str:
        response = client.messages.create(
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )
        return "".join(
            block.text for block in response.content if getattr(block, "type", None) == "text"
        )

    return _call


def openai_model_fn(
    model: str = DEFAULT_OPENAI_MODEL,
    *,
    api_key: str | None = None,
    base_url: str | None = None,
    max_tokens: int = 2048,
    temperature: float = 0.0,
) -> ModelFn:
    """Build a model function backed by the OpenAI Chat Completions API.

    Requires the ``openai`` package (``pip install cadsmith[openai]``) and an
    API key via ``api_key`` or ``OPENAI_API_KEY``. ``base_url`` lets you point
    at any OpenAI-compatible endpoint (e.g. a local server).
    """
    try:
        import openai
    except ImportError as exc:  # pragma: no cover - depends on optional extra
        raise ImportError(
            "the OpenAI backend needs the 'openai' package — "
            "install it with `pip install cadsmith[openai]`"
        ) from exc

    key = api_key or os.environ.get("OPENAI_API_KEY")
    if not key and not base_url:
        raise RuntimeError(
            "no OpenAI API key found — set OPENAI_API_KEY or pass api_key=..."
        )

    client = openai.OpenAI(api_key=key or "not-needed", base_url=base_url)

    def _call(system_prompt: str, user_prompt: str) -> str:
        response = client.chat.completions.create(
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        return response.choices[0].message.content or ""

    return _call


_BACKENDS = {
    "anthropic": anthropic_model_fn,
    "openai": openai_model_fn,
}


def get_model_fn(backend: str = "anthropic", model: str | None = None) -> ModelFn:
    """Resolve a built-in backend by name into a model function."""
    try:
        factory = _BACKENDS[backend]
    except KeyError:
        raise ValueError(
            f"unknown backend {backend!r} (choose from {', '.join(_BACKENDS)})"
        ) from None
    return factory(model) if model else factory()
