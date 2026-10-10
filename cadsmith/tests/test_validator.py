"""Validator tests against real OCCT geometry — auto-skip without cadquery."""

from __future__ import annotations

import pytest

cq = pytest.importorskip("cadquery")

from cadsmith.validator import validate_shape


def test_valid_box_passes():
    shape = cq.Workplane("XY").box(10, 10, 10)
    report = validate_shape(shape)
    assert report.ok is True
    assert report.n_solids == 1
    assert abs(report.volume - 1000.0) < 1e-6
    assert report.is_valid is True
    assert report.is_watertight is True
    assert "volume=1000.000" in report.describe()


def test_sketch_without_extrude_fails():
    # A flat rectangle is a wire, not a solid -> no volume.
    shape = cq.Workplane("XY").rect(20, 20)
    report = validate_shape(shape)
    assert report.ok is False
    assert report.n_solids == 0
    assert report.failure_message().startswith("invalid geometry")


def test_none_shape_fails():
    report = validate_shape(None)
    assert report.ok is False
    assert "no shape" in report.failure_message()


def test_units_mistake_flagged():
    # 50 metres expressed as 50000 mm — should trip the max_dim guard.
    shape = cq.Workplane("XY").box(50000, 10, 10)
    report = validate_shape(shape, max_dim=10000.0)
    assert report.ok is False
    assert any("units" in r for r in report.reasons)


def test_extreme_aspect_ratio_flagged():
    shape = cq.Workplane("XY").box(120, 2, 2)
    report = validate_shape(shape, max_aspect_ratio=20)
    assert report.ok is False
    assert any("aspect ratio" in r for r in report.reasons)


def test_aspect_ratio_guard_can_be_disabled():
    shape = cq.Workplane("XY").box(120, 2, 2)
    report = validate_shape(shape, max_aspect_ratio=None)
    assert report.ok is True


def test_box_with_through_hole_is_watertight():
    shape = cq.Workplane("XY").box(20, 20, 20).faces(">Z").workplane().hole(6)
    report = validate_shape(shape)
    assert report.ok is True
    assert report.is_watertight is True
