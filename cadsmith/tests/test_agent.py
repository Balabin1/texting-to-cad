"""Loop-logic tests. These stub the model and the evaluation step so they run
fast in CI without OpenCASCADE / cadquery installed."""

from __future__ import annotations

import pytest

import cadsmith.agent as agent_mod
from cadsmith.agent import CADAgent, _slugify
from cadsmith.runner import EvalResult
from cadsmith.validator import ValidationReport


def _ok_report():
    return ValidationReport(ok=True, volume=1000.0, bbox=(10, 10, 10), n_solids=1,
                            is_valid=True, is_watertight=True)


def _bad_report(reason="solid is not watertight (open shell)"):
    return ValidationReport(ok=False, reasons=[reason], n_solids=1)


def _ok(exported=None):
    return EvalResult(ok=True, report=_ok_report(), exported=exported or {})


def _fail_geometry(reason="solid is not watertight (open shell)"):
    return EvalResult(ok=False, error="invalid geometry: " + reason, report=_bad_report(reason))


def _fail_exec(error="execution error: AttributeError: no Wrkplane"):
    return EvalResult(ok=False, error=error, traceback="Traceback ...")


def _patch_eval(monkeypatch, results):
    """Feed scripted EvalResults, one per attempt."""
    it = iter(results)
    monkeypatch.setattr(agent_mod, "evaluate", lambda code, **k: next(it))


def test_success_first_try(monkeypatch):
    calls = []

    def model(system, user):
        calls.append(user)
        return "result = cq.Workplane('XY').box(10,10,10)"

    _patch_eval(monkeypatch, [_ok()])
    agent = CADAgent(model_fn=model, verbose=False)
    r = agent.generate("a 10mm cube", export=False)

    assert r.success is True
    assert r.n_attempts == 1
    assert r.final_code.startswith("result =")
    assert len(calls) == 1  # only the first prompt was used


def test_recovers_after_geometry_failure(monkeypatch):
    prompts_seen = []

    def model(system, user):
        prompts_seen.append(user)
        return "result = ..."

    _patch_eval(monkeypatch, [_fail_geometry(), _ok()])
    agent = CADAgent(model_fn=model, max_attempts=4, verbose=False)
    r = agent.generate("a mounting plate", export=False)

    assert r.success is True
    assert r.n_attempts == 2
    assert r.attempts[0].ok is False
    assert "watertight" in r.attempts[0].error
    assert r.attempts[1].ok is True
    # The second prompt must include the rejection so the model can self-correct.
    assert "REJECTED" in prompts_seen[1]
    assert "watertight" in prompts_seen[1]


def test_recovers_after_execution_error(monkeypatch):
    def model(system, user):
        return "result = cq.Wrkplane('XY')"  # typo -> raises

    _patch_eval(monkeypatch, [_fail_exec(), _ok()])
    agent = CADAgent(model_fn=model, verbose=False)
    r = agent.generate("a cube", export=False)

    assert r.success is True
    assert r.n_attempts == 2
    assert "execution error" in r.attempts[0].error


def test_gives_up_after_max_attempts(monkeypatch):
    def model(system, user):
        return "result = ..."

    _patch_eval(monkeypatch, [_fail_geometry(), _fail_geometry(), _fail_geometry()])
    agent = CADAgent(model_fn=model, max_attempts=3, verbose=False)
    r = agent.generate("an impossible part", export=False)

    assert r.success is False
    assert r.n_attempts == 3
    assert all(not a.ok for a in r.attempts)
    assert r.final_code is None


def test_exports_recorded(monkeypatch):
    def model(system, user):
        return "result = ..."

    exported = {"stl": "out/a_bracket.stl", "step": "out/a_bracket.step"}
    _patch_eval(monkeypatch, [_ok(exported=exported)])
    agent = CADAgent(model_fn=model, verbose=False)
    r = agent.generate("a bracket", export=False)

    assert r.exports == exported
    assert r.stl_path == "out/a_bracket.stl"
    assert r.step_path == "out/a_bracket.step"


def test_summary_contains_attempts(monkeypatch):
    def model(system, user):
        return "result = ..."

    _patch_eval(monkeypatch, [_fail_geometry(), _ok()])
    agent = CADAgent(model_fn=model, verbose=False)
    r = agent.generate("a bracket", export=False)
    s = r.summary()
    assert "success: True" in s
    assert "[FAIL] attempt 1" in s
    assert "[OK ] attempt 2" in s


def test_invalid_sandbox_rejected():
    with pytest.raises(ValueError):
        CADAgent(model_fn=lambda s, u: "", sandbox="nope")


def test_slugify():
    assert _slugify("a 60x40x10mm mounting plate") == "a_60x40x10mm_mounting_plate"
    assert _slugify("!!!") == "part"
    assert len(_slugify("x" * 200)) <= 48
