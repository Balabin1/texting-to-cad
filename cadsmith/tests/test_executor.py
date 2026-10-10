"""Executor tests. Most need cadquery/OCCT and auto-skip without it; the
code-fence stripping is pure-Python and always runs."""

from __future__ import annotations

import pytest

from cadsmith.executor import execute_cadquery

# These tests exercise real execution and need cadquery/OCCT.
cq = pytest.importorskip("cadquery")


def test_executes_box():
    ex = execute_cadquery("result = cq.Workplane('XY').box(10, 10, 10)")
    assert ex.ok is True
    assert ex.shape is not None


def test_finds_result_without_name():
    # No variable called `result`; executor should still locate the Workplane.
    ex = execute_cadquery("plate = cq.Workplane('XY').box(5, 5, 5)")
    assert ex.ok is True
    assert ex.shape is not None


def test_syntax_error_captured():
    ex = execute_cadquery("result = cq.Workplane('XY'.box(1,1,1)")
    assert ex.ok is False
    assert "execution error" in ex.error


def test_disallowed_import_blocked():
    ex = execute_cadquery("import os\nresult = os.getcwd()")
    assert ex.ok is False
    assert "not allowed" in ex.error or "execution error" in ex.error


def test_math_import_allowed():
    ex = execute_cadquery(
        "import math\nresult = cq.Workplane('XY').box(math.pi, 2, 2)"
    )
    assert ex.ok is True
