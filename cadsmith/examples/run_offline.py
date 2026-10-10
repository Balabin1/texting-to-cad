"""Run the cadsmith loop with a canned 'model' — no API key required.

The fake model deliberately fails its first attempt (it returns a flat sketch
that was never extruded, so the validator rejects it for having no solid /
zero volume), then 'corrects' itself into a real box on the retry. This lets
you watch the executor and the geometry validator do real work on real OCCT
geometry without spending a token.

    python examples/run_offline.py

Requires cadquery to be installed (the geometry checks need OpenCASCADE).
"""

from __future__ import annotations

import sys

from cadsmith import CADAgent


# A flat 20x20 rectangle that was never given thickness -> no solid, zero volume.
_BROKEN = """
result = cq.Workplane("XY").rect(20, 20)
"""

# A proper 20mm cube with a 6mm through-hole.
_FIXED = """
result = (
    cq.Workplane("XY")
    .box(20, 20, 20)
    .faces(">Z")
    .workplane()
    .hole(6)
)
"""


def canned_model(system_prompt: str, user_prompt: str) -> str:
    """Return broken code first, fixed code once an error is fed back."""
    is_retry = "REJECTED" in user_prompt
    return _FIXED if is_retry else _BROKEN


def main() -> int:
    try:
        import cadquery  # noqa: F401
    except Exception:
        print(
            "This example needs cadquery installed (the geometry checks use "
            "OpenCASCADE).\n  pip install cadquery",
            file=sys.stderr,
        )
        return 1

    agent = CADAgent(model_fn=canned_model, max_attempts=4, output_dir="out")
    result = agent.generate("a 20mm cube with a 6mm hole through the top")

    print()
    print(result.summary())
    print()
    print("Final working code:\n")
    print(result.final_code)
    return 0 if result.success else 1


if __name__ == "__main__":
    raise SystemExit(main())
