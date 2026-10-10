"""Execute → validate → export as a single, serializable step.

This is the shared core used by both execution backends:

* **in-process** (:func:`evaluate`) — fast, returns live results;
* **subprocess** (:func:`evaluate_subprocess`) — isolates the generated code in
  a child process with a hard timeout, so a hallucinated infinite loop or a
  hard crash can't take the agent down with it.

Everything here is JSON-serializable so the two backends are interchangeable.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from dataclasses import dataclass, field

from .executor import execute_cadquery
from .validator import ValidationReport, validate_shape

# Default formats and the file extension each maps to.
SUPPORTED_FORMATS = ("stl", "step", "amf", "3mf")


@dataclass
class EvalResult:
    """Outcome of running one code block all the way through to export."""

    ok: bool
    error: str | None = None
    traceback: str | None = None
    report: ValidationReport | None = None
    exported: dict[str, str] = field(default_factory=dict)  # format -> path


def _export_formats(result_obj, paths: dict[str, str]) -> dict[str, str]:
    from cadquery import exporters

    written: dict[str, str] = {}
    for fmt, path in paths.items():
        directory = os.path.dirname(path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        exporters.export(result_obj, path)
        written[fmt] = path
    return written


def evaluate(
    code: str,
    *,
    min_volume: float = 1.0,
    max_dim: float = 10000.0,
    export: dict[str, str] | None = None,
) -> EvalResult:
    """Run ``code`` in-process, measure it, and (if valid) export it.

    ``export`` maps a format name (e.g. ``"stl"``) to an output path. Files are
    only written when the geometry validates.
    """
    ex = execute_cadquery(code)
    if not ex.ok:
        return EvalResult(ok=False, error=ex.error, traceback=ex.traceback)

    report = validate_shape(ex.shape, min_volume=min_volume, max_dim=max_dim)
    if not report.ok:
        return EvalResult(ok=False, error=report.failure_message(), report=report)

    exported: dict[str, str] = {}
    if export:
        exported = _export_formats(ex.result_obj, export)
    return EvalResult(ok=True, report=report, exported=exported)


# --- serialization (for the subprocess boundary) -------------------------
def result_to_dict(res: EvalResult) -> dict:
    report = None
    if res.report is not None:
        report = {
            "ok": res.report.ok,
            "reasons": list(res.report.reasons),
            "volume": res.report.volume,
            "bbox": list(res.report.bbox) if res.report.bbox else None,
            "n_solids": res.report.n_solids,
            "is_valid": res.report.is_valid,
            "is_watertight": res.report.is_watertight,
        }
    return {
        "ok": res.ok,
        "error": res.error,
        "traceback": res.traceback,
        "report": report,
        "exported": res.exported,
    }


def result_from_dict(data: dict) -> EvalResult:
    report = None
    rd = data.get("report")
    if rd is not None:
        report = ValidationReport(
            ok=rd["ok"],
            reasons=list(rd.get("reasons", [])),
            volume=rd.get("volume"),
            bbox=tuple(rd["bbox"]) if rd.get("bbox") else None,
            n_solids=rd.get("n_solids", 0),
            is_valid=rd.get("is_valid"),
            is_watertight=rd.get("is_watertight"),
        )
    return EvalResult(
        ok=data["ok"],
        error=data.get("error"),
        traceback=data.get("traceback"),
        report=report,
        exported=data.get("exported") or {},
    )


def evaluate_subprocess(
    code: str,
    *,
    min_volume: float = 1.0,
    max_dim: float = 10000.0,
    export: dict[str, str] | None = None,
    timeout: float = 30.0,
) -> EvalResult:
    """Run ``code`` in a child process with a hard ``timeout`` (seconds).

    The child imports cadquery fresh and runs the same :func:`evaluate`, so
    behaviour matches the in-process path — but a timeout or a hard crash is
    caught here instead of hanging or killing the parent.
    """
    payload = json.dumps(
        {"code": code, "min_volume": min_volume, "max_dim": max_dim, "export": export or {}}
    )
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "cadsmith.worker"],
            input=payload,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired:
        return EvalResult(
            ok=False,
            error=f"execution timed out after {timeout:g}s (possible infinite loop)",
        )

    out = proc.stdout.strip()
    if not out:
        tail = (proc.stderr or "").strip()[-400:]
        return EvalResult(ok=False, error=f"worker produced no output: {tail}")
    try:
        data = json.loads(out.splitlines()[-1])
    except json.JSONDecodeError:
        tail = (proc.stderr or proc.stdout).strip()[-400:]
        return EvalResult(ok=False, error=f"worker returned malformed output: {tail}")
    return result_from_dict(data)
