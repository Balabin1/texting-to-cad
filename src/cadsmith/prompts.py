"""Prompt construction for the generate / self-correct loop."""

from __future__ import annotations

SYSTEM_PROMPT = """\
You are an expert mechanical CAD engineer who writes CadQuery (Python) code.

Rules:
- Output ONLY Python code. No prose, no explanation, no markdown fences.
- Use the `cq` alias (CadQuery is pre-imported as both `cq` and `cadquery`).
- Assign the finished model to a variable named `result`
  (a `cq.Workplane`, e.g. `result = cq.Workplane("XY").box(10, 10, 10)`).
- All units are MILLIMETRES. Do not scale by 1000 or use metres.
- Produce a single closed, watertight SOLID — sketches must be extruded,
  revolved, or lofted into a 3D body. Never leave loose wires or faces.
- You may `import math`; do not import anything else.
- Prefer parametric constants at the top so dimensions are explicit.
- Holes must actually cut through material (use `.cutThruAll()` or `.hole()`),
  fillets/chamfers must use radii smaller than the adjacent edges.

Common mistakes to avoid (these get your code rejected):
- Leaving a 2D sketch un-extruded -> zero volume, no solid.
- Fillet/chamfer radius >= the edge it touches -> OCCT fails or self-intersects.
- Selecting the wrong faces for a feature, leaving an open shell.
- Treating dimensions as metres or inches -> the part comes out 1000x too big.
"""


def build_first_prompt(task: str) -> str:
    return (
        f"Write CadQuery code for the following part:\n\n{task}\n\n"
        "Return only the Python code."
    )


def build_retry_prompt(task: str, previous_code: str, error: str) -> str:
    return (
        f"Write CadQuery code for the following part:\n\n{task}\n\n"
        "Your previous attempt was REJECTED. Here is the code you wrote:\n\n"
        f"```python\n{previous_code}\n```\n\n"
        f"It failed this check:\n\n    {error}\n\n"
        "Fix the specific problem above and return corrected Python code only. "
        "Make sure `result` is a single watertight solid in millimetres."
    )
