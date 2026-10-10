"""End-to-end runner tests against real OCCT — auto-skip without cadquery."""

from __future__ import annotations

import pytest

cq = pytest.importorskip("cadquery")

from cadsmith.runner import (
    EvalResult,
    evaluate,
    evaluate_subprocess,
    result_from_dict,
    result_to_dict,
)


def test_evaluate_ok():
    ev = evaluate("result = cq.Workplane('XY').box(10, 10, 10)")
    assert ev.ok is True
    assert ev.report.is_watertight is True


def test_evaluate_geometry_failure():
    ev = evaluate("result = cq.Workplane('XY').rect(20, 20)")
    assert ev.ok is False
    assert "invalid geometry" in ev.error


def test_evaluate_exports(tmp_path):
    stl = str(tmp_path / "cube.stl")
    step = str(tmp_path / "cube.step")
    ev = evaluate(
        "result = cq.Workplane('XY').box(10, 10, 10)",
        export={"stl": stl, "step": step},
    )
    assert ev.ok is True
    assert ev.exported == {"stl": stl, "step": step}
    assert (tmp_path / "cube.stl").exists()
    assert (tmp_path / "cube.step").exists()


def test_roundtrip_serialization():
    ev = evaluate("result = cq.Workplane('XY').box(10, 10, 10)")
    again = result_from_dict(result_to_dict(ev))
    assert again.ok == ev.ok
    assert again.report.is_watertight == ev.report.is_watertight
    assert abs(again.report.volume - ev.report.volume) < 1e-6


def test_subprocess_matches_inprocess():
    ev = evaluate_subprocess("result = cq.Workplane('XY').box(10, 10, 10)", timeout=60)
    assert ev.ok is True
    assert abs(ev.report.volume - 1000.0) < 1e-6


def test_subprocess_timeout_is_caught():
    # An infinite loop must be killed by the timeout, not hang the test.
    ev = evaluate_subprocess("while True:\n    pass\nresult = None", timeout=2)
    assert ev.ok is False
    assert "timed out" in ev.error


def test_subprocess_reports_geometry_failure():
    ev = evaluate_subprocess("result = cq.Workplane('XY').rect(20, 20)", timeout=60)
    assert ev.ok is False
    assert "invalid geometry" in ev.error
