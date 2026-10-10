"""The self-correcting text-to-CAD agent.

``CADAgent.generate`` asks a model for CadQuery code, executes it, measures the
geometry, and — if anything is wrong — feeds the exact failure back and retries
until the part verifies or attempts run out.
"""

from __future__ import annotations

import os
import re
import sys
from dataclasses import dataclass, field

from .executor import strip_code_fences
from .prompts import build_first_prompt, build_retry_prompt, SYSTEM_PROMPT
from .runner import EvalResult, evaluate, evaluate_subprocess
from .validator import ValidationReport

DEFAULT_FORMATS = ("stl", "step")


@dataclass
class AttemptRecord:
    """What happened on one pass through the loop."""

    index: int  # 1-based
    code: str
    ok: bool
    error: str | None = None  # the failure fed back to the model (None on success)
    traceback: str | None = None
    validation: ValidationReport | None = None


@dataclass
class GenerationResult:
    """The full result of a ``generate`` call."""

    prompt: str
    success: bool
    attempts: list[AttemptRecord] = field(default_factory=list)
    final_code: str | None = None
    exports: dict[str, str] = field(default_factory=dict)  # format -> path

    @property
    def n_attempts(self) -> int:
        return len(self.attempts)

    @property
    def stl_path(self) -> str | None:
        return self.exports.get("stl")

    @property
    def step_path(self) -> str | None:
        return self.exports.get("step")

    def summary(self) -> str:
        lines = ["=" * 60, f"prompt: {self.prompt!r}"]
        lines.append(f"success: {self.success}  ({self.n_attempts} attempt(s))")
        for a in self.attempts:
            tag = "OK " if a.ok else "FAIL"
            detail = "" if a.ok else (a.error or "")
            lines.append(f"  [{tag}] attempt {a.index}: {detail}".rstrip())
        for fmt, path in self.exports.items():
            lines.append(f"{fmt}:  {path}")
        lines.append("=" * 60)
        return "\n".join(lines)


def _slugify(text: str, max_len: int = 48) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return (slug[:max_len].rstrip("_")) or "part"


class CADAgent:
    """Generate a *validated* CadQuery model from a natural-language prompt."""

    def __init__(
        self,
        model_fn=None,
        *,
        max_attempts: int = 4,
        output_dir: str = "out",
        formats=DEFAULT_FORMATS,
        min_volume: float = 1.0,
        max_dim: float = 10000.0,
        sandbox: str = "inprocess",
        timeout: float = 30.0,
        backend: str = "anthropic",
        model: str | None = None,
        verbose: bool = True,
    ):
        if sandbox not in ("inprocess", "subprocess"):
            raise ValueError("sandbox must be 'inprocess' or 'subprocess'")
        self.max_attempts = max(1, int(max_attempts))
        self.output_dir = output_dir
        self.formats = tuple(formats)
        self.min_volume = min_volume
        self.max_dim = max_dim
        self.sandbox = sandbox
        self.timeout = timeout
        self.verbose = verbose
        self._model_fn = model_fn
        self._backend = backend
        self._model_name = model

    # -- model resolution --------------------------------------------------
    def _get_model_fn(self):
        if self._model_fn is not None:
            return self._model_fn
        from .models import get_model_fn

        self._model_fn = get_model_fn(self._backend, self._model_name)
        return self._model_fn

    def _log(self, msg: str) -> None:
        if self.verbose:
            print(f"[cadsmith] {msg}", file=sys.stderr)

    # -- run one block of code (in-process or sandboxed) -------------------
    def _run(self, code: str, export: dict[str, str] | None) -> EvalResult:
        if self.sandbox == "subprocess":
            return evaluate_subprocess(
                code, min_volume=self.min_volume, max_dim=self.max_dim,
                export=export, timeout=self.timeout,
            )
        return evaluate(
            code, min_volume=self.min_volume, max_dim=self.max_dim, export=export,
        )

    # -- the loop ----------------------------------------------------------
    def generate(self, prompt: str, *, export: bool = True) -> GenerationResult:
        model_fn = self._get_model_fn()
        result = GenerationResult(prompt=prompt, success=False)

        export_paths: dict[str, str] | None = None
        if export:
            slug = _slugify(prompt)
            export_paths = {
                fmt: os.path.join(self.output_dir, f"{slug}.{fmt}") for fmt in self.formats
            }

        last_code: str | None = None
        last_error: str | None = None

        for i in range(1, self.max_attempts + 1):
            self._log(f"attempt {i}/{self.max_attempts}: querying model")
            if i == 1 or last_code is None:
                user_prompt = build_first_prompt(prompt)
            else:
                user_prompt = build_retry_prompt(prompt, last_code, last_error or "")

            raw = model_fn(SYSTEM_PROMPT, user_prompt)
            code = strip_code_fences(raw)
            last_code = code

            ev = self._run(code, export_paths)
            if not ev.ok:
                last_error = ev.error
                self._log(f"attempt {i}: {ev.error}")
                result.attempts.append(
                    AttemptRecord(
                        index=i, code=code, ok=False, error=ev.error,
                        traceback=ev.traceback, validation=ev.report,
                    )
                )
                continue

            # Success.
            self._log(f"attempt {i}: success — geometry validated")
            result.attempts.append(
                AttemptRecord(index=i, code=code, ok=True, validation=ev.report)
            )
            result.success = True
            result.final_code = code
            result.exports = dict(ev.exported)
            if ev.exported:
                self._log("exported " + ", ".join(ev.exported.values()))
            break

        if not result.success:
            self._log(f"gave up after {self.max_attempts} attempt(s)")
        return result
