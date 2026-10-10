"""Geometric validation — treat the resulting solid as ground truth.

The validator never trusts that code "looks right"; it measures the actual
B-Rep and reports concrete, model-readable failures so the agent can self
correct. All OpenCASCADE/cadquery imports are deferred to call time so that
the loop logic in :mod:`cadsmith.agent` stays importable (and testable) on
machines without OCCT installed.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ValidationReport:
    """The outcome of measuring a single candidate solid."""

    ok: bool
    reasons: list[str] = field(default_factory=list)
    volume: float | None = None
    bbox: tuple[float, float, float] | None = None
    n_solids: int = 0
    is_valid: bool | None = None
    is_watertight: bool | None = None

    def describe(self) -> str:
        """One-line measurement summary (mirrors the README example).

        Does not lead with ``ok`` — callers typically print that separately,
        e.g. ``print(report.ok, report.describe())``.
        """
        parts = []
        if self.volume is not None:
            parts.append(f"volume={self.volume:.3f} mm^3")
        if self.bbox is not None:
            x, y, z = self.bbox
            parts.append(f"bbox={x:.1f}x{y:.1f}x{z:.1f} mm")
        parts.append(f"solids={self.n_solids}")
        if self.is_valid is not None:
            parts.append(f"valid={self.is_valid}")
        if self.is_watertight is False:
            parts.append("watertight=False")
        return ", ".join(parts)

    def failure_message(self) -> str | None:
        """A concise reason string to feed back to the model, or None if ok."""
        if self.ok:
            return None
        return "invalid geometry: " + "; ".join(self.reasons)


def _to_shape(shape):
    """Coerce a cadquery Workplane/Shape into a cadquery Shape we can measure."""
    # Workplane -> first stored value
    if hasattr(shape, "val") and not hasattr(shape, "Volume"):
        try:
            shape = shape.val()
        except Exception:  # pragma: no cover - defensive
            pass
    return shape


def _count_free_edges(wrapped) -> int:
    """Number of edges that border fewer than two faces (open-shell markers).

    A watertight solid has every edge shared by exactly two faces. Free edges
    (belonging to a single face, or to none) mean the shell is open and the
    part will leak when sliced for 3D printing.
    """
    from OCP.TopAbs import TopAbs_EDGE, TopAbs_FACE
    from OCP.TopExp import TopExp
    from OCP.TopTools import TopTools_IndexedDataMapOfShapeListOfShape
    from OCP.TopoDS import TopoDS

    edge_to_faces = TopTools_IndexedDataMapOfShapeListOfShape()
    TopExp.MapShapesAndAncestors_s(wrapped, TopAbs_EDGE, TopAbs_FACE, edge_to_faces)

    free = 0
    for i in range(1, edge_to_faces.Extent() + 1):
        edge = TopoDS.Edge_s(edge_to_faces.FindKey(i))
        # Degenerate edges (e.g. the apex of a cone) are not real boundaries.
        from OCP.BRep import BRep_Tool

        if BRep_Tool.Degenerated_s(edge):
            continue
        if edge_to_faces.FindFromIndex(i).Extent() < 2:
            free += 1
    return free


def validate_shape(
    shape,
    *,
    min_volume: float = 1.0,
    max_dim: float = 10000.0,
    max_aspect_ratio: float | None = 1000.0,
) -> ValidationReport:
    """Measure ``shape`` and decide whether it is a usable solid.

    Parameters
    ----------
    shape:
        A cadquery ``Workplane`` or ``Shape`` (the executed ``result``).
    min_volume:
        Reject anything below this volume (mm^3). Catches sketches that were
        never extruded into a solid.
    max_dim:
        Reject any bounding-box dimension above this (mm). Catches unit
        mistakes that scale a model thousands of times too large.
    max_aspect_ratio:
        Reject extremely needle-like or sheet-like solids whose largest nonzero
        bounding-box dimension dwarfs the smallest. Set to ``None`` to disable
        this printable-geometry guard.
    """
    report = ValidationReport(ok=False)

    if shape is None:
        report.reasons.append("no shape produced (did the code assign `result`?)")
        return report

    shape = _to_shape(shape)

    # --- contains a solid -------------------------------------------------
    try:
        solids = shape.Solids()
    except Exception as exc:
        report.reasons.append(f"could not inspect solids ({exc})")
        return report
    report.n_solids = len(solids)
    if report.n_solids == 0:
        report.reasons.append("no solid present (wires/faces left un-lofted or un-extruded)")
        # keep measuring what we can, but this is already a failure

    # --- volume -----------------------------------------------------------
    try:
        report.volume = float(shape.Volume())
    except Exception as exc:
        report.reasons.append(f"could not compute volume ({exc})")
        report.volume = 0.0
    if report.volume < min_volume:
        report.reasons.append(
            f"volume {report.volume:.3f} mm^3 below threshold {min_volume} "
            "(sketch probably never extruded into a solid)"
        )

    # --- bounding box -----------------------------------------------------
    try:
        bb = shape.BoundingBox()
        report.bbox = (float(bb.xlen), float(bb.ylen), float(bb.zlen))
    except Exception as exc:  # pragma: no cover - defensive
        report.reasons.append(f"could not compute bounding box ({exc})")
    if report.bbox is not None:
        x, y, z = report.bbox
        if min(x, y, z) <= 0:
            report.reasons.append("degenerate bounding box (a dimension is zero)")
        if max(x, y, z) > max_dim:
            report.reasons.append(
                f"bounding box {max(x, y, z):.1f} mm exceeds {max_dim} mm "
                "(likely a units mistake — CadQuery works in millimetres)"
            )
        if max_aspect_ratio is not None:
            smallest = min(x, y, z)
            largest = max(x, y, z)
            if smallest > 0:
                aspect_ratio = largest / smallest
                if aspect_ratio > max_aspect_ratio:
                    report.reasons.append(
                        f"bounding box aspect ratio {aspect_ratio:.1f}:1 exceeds {max_aspect_ratio:.1f}:1 "
                        "(thin feature is likely unprintable or a unit-scale mistake)"
                    )

    # --- OCCT validity ----------------------------------------------------
    try:
        report.is_valid = bool(shape.isValid())
    except Exception as exc:  # pragma: no cover - defensive
        report.is_valid = None
        report.reasons.append(f"could not run validity check ({exc})")
    if report.is_valid is False:
        report.reasons.append("malformed B-Rep (self-intersecting or invalid geometry)")

    # --- watertight -------------------------------------------------------
    if report.n_solids > 0:
        try:
            free = _count_free_edges(shape.wrapped)
            report.is_watertight = free == 0
            if free > 0:
                report.reasons.append(
                    f"solid is not watertight ({free} free edge(s) — open shell "
                    "that won't 3D-print)"
                )
        except Exception as exc:  # pragma: no cover - defensive
            report.is_watertight = None
            report.reasons.append(f"could not run watertight check ({exc})")

    report.ok = len(report.reasons) == 0
    return report
