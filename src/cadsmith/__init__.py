"""cadsmith — a self-correcting text-to-CAD agent built on CadQuery."""

from __future__ import annotations

from .agent import AttemptRecord, CADAgent, GenerationResult
from .executor import ExecutionResult, execute_cadquery, strip_code_fences
from .models import anthropic_model_fn, get_model_fn, openai_model_fn
from .runner import EvalResult, evaluate, evaluate_subprocess
from .validator import ValidationReport, validate_shape

__version__ = "0.2.0"

__all__ = [
    "CADAgent",
    "GenerationResult",
    "AttemptRecord",
    "execute_cadquery",
    "ExecutionResult",
    "strip_code_fences",
    "validate_shape",
    "ValidationReport",
    "evaluate",
    "evaluate_subprocess",
    "EvalResult",
    "anthropic_model_fn",
    "openai_model_fn",
    "get_model_fn",
    "__version__",
]
