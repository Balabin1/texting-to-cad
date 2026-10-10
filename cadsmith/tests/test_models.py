"""Backend-dispatch tests — no network, no API keys, no cadquery needed."""

from __future__ import annotations

import pytest

from cadsmith.models import get_model_fn


def test_unknown_backend_rejected():
    with pytest.raises(ValueError):
        get_model_fn("llama-on-toast")


def test_anthropic_requires_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    # Either the package is missing (ImportError) or the key is (RuntimeError).
    with pytest.raises((RuntimeError, ImportError)):
        get_model_fn("anthropic")


def test_openai_requires_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises((RuntimeError, ImportError)):
        get_model_fn("openai")
