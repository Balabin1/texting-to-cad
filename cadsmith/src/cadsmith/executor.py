"""Run LLM-generated CadQuery code and capture what came back.

The code is executed in a namespace with a *restricted* ``__builtins__`` and a
whitelisted importer. This stops casual mistakes (file/network access, ``os``,
``subprocess``) but is **not** a security sandbox against adversarial code —
see the README's Security section.
"""

from __future__ import annotations

import io
import textwrap
import traceback
from contextlib import redirect_stdout
from dataclasses import dataclass

# Modules generated geometry code is legitimately allowed to import.
_ALLOWED_IMPORTS = {
    "math",
    "cmath",
    "cadquery",
    "cadquery.selectors",
    "cadquery.func",
    "numpy",
}

# Builtins that are safe and frequently needed by geometry code.
_SAFE_BUILTIN_NAMES = (
    "abs min max round sum range len enumerate zip map filter sorted reversed "
    "list tuple dict set frozenset str int float bool complex bytes "
    "isinstance issubclass getattr hasattr setattr type repr format "
    "print divmod pow all any next iter slice property staticmethod "
    "classmethod object Exception ValueError TypeError ZeroDivisionError "
    "ArithmeticError RuntimeError True False None"
).split()


@dataclass
class ExecutionResult:
    """Outcome of executing one block of generated code."""

    ok: bool
    result_obj: object | None = None  # the raw `result` (Workplane/Shape) for export
    shape: object | None = None  # a cadquery Shape suitable for measuring
    error: str | None = None  # concise, model-readable error
    traceback: str | None = None  # full traceback (for logs / records)
    stdout: str = ""


def strip_code_fences(text: str) -> str:
    """Remove ```python ... ``` fences and stray prose around a code block."""
    text = text.strip()
    if "```" not in text:
        return text
    out: list[str] = []
    inside = False
    saw_fence = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            saw_fence = True
            inside = not inside
            continue
        if inside:
            out.append(line)
    # If we never closed a fence (or there were none usable), fall back to raw.
    return "\n".join(out).strip() if saw_fence and out else text


def _restricted_builtins():
    import builtins as _b

    safe = {name: getattr(_b, name) for name in _SAFE_BUILTIN_NAMES if hasattr(_b, name)}

    def _guarded_import(name, globals=None, locals=None, fromlist=(), level=0):
        root = name.split(".")[0]
        if name in _ALLOWED_IMPORTS or root in _ALLOWED_IMPORTS:
            return _b.__import__(name, globals, locals, fromlist, level)
        raise ImportError(
            f"import of '{name}' is not allowed in generated CadQuery code"
        )

    safe["__import__"] = _guarded_import
    return safe


def _extract_shape(result_obj):
    """Best-effort conversion of the executed result into a cadquery Shape."""
    if result_obj is None:
        return None
    # A Workplane has .val(); a Shape has .Volume().
    if hasattr(result_obj, "Volume"):
        return result_obj
    if hasattr(result_obj, "val"):
        try:
            return result_obj.val()
        except Exception:
            return result_obj
    return result_obj


def _find_result(namespace):
    """Find the produced model: prefer `result`, else scan for a Workplane/Shape."""
    if "result" in namespace and namespace["result"] is not None:
        return namespace["result"]
    # Fall back to the last assigned Workplane / Shape in the namespace.
    candidate = None
    for value in namespace.values():
        if hasattr(value, "val") or hasattr(value, "Volume"):
            candidate = value
    return candidate


def execute_cadquery(code: str, *, extra_globals: dict | None = None) -> ExecutionResult:
    """Execute generated CadQuery ``code`` and return what it produced.

    The code is expected to assign its model to a variable named ``result``
    (a ``cadquery.Workplane`` or ``Shape``). If it doesn't, the executor falls
    back to the last Workplane/Shape it can find in the namespace.
    """
    try:
        import cadquery as cq
    except Exception as exc:  # pragma: no cover - exercised only without cadquery
        return ExecutionResult(
            ok=False,
            error=f"cadquery is not available: {exc}",
            traceback=None,
        )

    code = strip_code_fences(code)

    namespace: dict = {
        "__builtins__": _restricted_builtins(),
        "cq": cq,
        "cadquery": cq,
    }
    if extra_globals:
        namespace.update(extra_globals)

    stdout = io.StringIO()
    try:
        with redirect_stdout(stdout):
            exec(compile(code, "<cadsmith-generated>", "exec"), namespace, namespace)
    except Exception as exc:
        tb = traceback.format_exc()
        # Trim the executor's own frames; keep the generated-code context.
        concise = f"{type(exc).__name__}: {exc}"
        return ExecutionResult(
            ok=False,
            error=f"execution error: {concise}",
            traceback=_trim_traceback(tb),
            stdout=stdout.getvalue(),
        )

    result_obj = _find_result(namespace)
    if result_obj is None:
        return ExecutionResult(
            ok=False,
            error="code ran but produced no model (assign your part to `result`)",
            stdout=stdout.getvalue(),
        )

    return ExecutionResult(
        ok=True,
        result_obj=result_obj,
        shape=_extract_shape(result_obj),
        stdout=stdout.getvalue(),
    )


def _trim_traceback(tb: str, keep: int = 12) -> str:
    """Keep the tail of a traceback (the part nearest the actual error)."""
    lines = tb.strip().splitlines()
    if len(lines) <= keep:
        return tb.strip()
    return "...\n" + "\n".join(lines[-keep:])
