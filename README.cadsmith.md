# cadsmith

**A self-correcting text-to-CAD agent built on [CadQuery](https://github.com/CadQuery/cadquery).**

Turn a plain-English description into a *validated* parametric 3D model. cadsmith asks an LLM for CadQuery code, **runs it**, **measures the resulting geometry**, and if anything is wrong — a syntax error, a missing extrude, a units mistake, an open shell — it feeds the exact failure back to the model and tries again until the part actually verifies.

```
$ cadsmith "a 60x40x10mm mounting plate with four M3 corner holes and filleted edges"

[cadsmith] attempt 1/4: querying model
[cadsmith] attempt 1: invalid geometry — solid is not watertight (open shell)
[cadsmith] attempt 2/4: querying model
[cadsmith] attempt 2: success — geometry validated
[cadsmith] exported out/a_60x40x10mm_mounting_plate.stl and .step
============================================================
prompt: 'a 60x40x10mm mounting plate with four M3 corner holes and filleted edges'
success: True  (2 attempt(s))
  [FAIL] attempt 1: invalid geometry: solid is not watertight (open shell — won't 3D-print)
  [OK ] attempt 2:
stl:  out/a_60x40x10mm_mounting_plate.stl
step: out/a_60x40x10mm_mounting_plate.step
============================================================
```

## Why this exists

Every recent text-to-CAD paper (Text2CAD, CAD-Coder, Text-to-CadQuery, FutureCAD…) converges on generating CadQuery/Python because pretrained LLMs are already good at it. But they all note the same failure mode: **a single LLM call produces code that frequently doesn't execute, or builds degenerate geometry.** The usual "fix" is fine-tuning a bigger model on a bigger dataset.

cadsmith takes the cheaper, orthogonal route: **treat geometry as ground truth and close the loop.** Instead of trusting the first generation, it executes the code and runs real geometric checks, then lets the model self-correct from concrete feedback. This works with *any* model — no fine-tuning required — and turns an unreliable one-shot into a reliable agent.

What it checks after every generation:

| Check | Catches |
|---|---|
| Executes without raising | Hallucinated APIs, syntax errors, bad fillet radii |
| Volume above threshold | Sketches that were never extruded into a solid |
| Bounding box sane | Units mistakes (model 10,000× too big) |
| Contains a solid | Wires/faces left un-lofted |
| OCCT validity (`BRepCheck`) | Self-intersecting / malformed B-Rep |
| Watertight (no free edges) | Open shells that won't 3D-print |

## Install

```bash
pip install cadsmith            # core (pulls in cadquery)
pip install cadsmith[anthropic] # + the default Claude backend
pip install cadsmith[openai]    # + the OpenAI backend
```

CadQuery supports Python 3.9–3.12. The easiest install is via conda:

```bash
conda create -n cadsmith python=3.12 cadquery -c conda-forge
conda activate cadsmith
pip install "cadsmith[anthropic]"
```

## Use

### CLI

```bash
export ANTHROPIC_API_KEY=sk-...

cadsmith "a hexagonal nut, 10mm across flats, M6 threaded hole"
cadsmith "cable clip for a 6mm cable, screw mount" --attempts 6 --out parts/
cadsmith "20mm cube" --code-only                       # print the code, don't export
cadsmith "a 30mm gear" --format stl,step,amf           # choose export formats
cadsmith "a knurled knob" --sandbox subprocess --timeout 20  # isolate + time-limit codegen
cadsmith "a 10mm washer" --backend openai --model gpt-4o-mini
```

Flags: `--attempts/-n`, `--out/-o`, `--format/-f` (`stl,step,amf,3mf`),
`--backend` (`anthropic`|`openai`), `--model`, `--sandbox`
(`inprocess`|`subprocess`), `--timeout`, `--code-only`, `--quiet/-q`.

### Library

```python
from cadsmith import CADAgent

agent = CADAgent(max_attempts=4, output_dir="parts")
result = agent.generate("a 30mm pulley with a 5mm bore and a v-groove")

print(result.success, result.n_attempts)
print(result.final_code)     # the CadQuery that actually worked
print(result.stl_path)       # exported STL
print(result.summary())      # per-attempt breakdown
```

### Backends

Two backends ship built in; pick one with `backend=` (and optionally `model=`):

```python
CADAgent(backend="anthropic")                       # default
CADAgent(backend="openai", model="gpt-4o-mini")
```

Or **bring your own** — the agent takes any callable
`(system_prompt, user_prompt) -> str`, so a local model or any provider works:

```python
def my_model(system_prompt: str, user_prompt: str) -> str:
    ...  # call your LLM, return the text
    return response_text

agent = CADAgent(model_fn=my_model)
```

### Sandboxed execution

By default generated code runs in-process (fast). For untrusted models or
runaway code, run each attempt in a child process with a hard timeout:

```python
agent = CADAgent(sandbox="subprocess", timeout=20)   # kills infinite loops
```

### Validate code you already have

The executor and validator are usable standalone:

```python
from cadsmith import execute_cadquery, validate_shape

ex = execute_cadquery("result = cq.Workplane('XY').box(10,10,10)")
report = validate_shape(ex.shape)
print(report.ok, report.describe())
# True volume=1000.000 mm^3, bbox=10.0x10.0x10.0 mm, solids=1, valid=True
```

## How the loop works

```
                 ┌─────────────────────────────────────────┐
   prompt ─────▶ │  build prompt (task, or task+error+code) │
                 └────────────────────┬────────────────────┘
                                      ▼
                              LLM writes CadQuery
                                      ▼
                         execute in sandboxed namespace
                                      ▼
                   ┌──────────────────┴──────────────────┐
              raised?                                  ran OK
                   │                                      │
                   ▼                                      ▼
         capture traceback                      validate geometry
                   │                            (volume, bbox/aspect ratio,
                   │                             solid, validity, watertight)
                   │                                      │
                   │                          ┌───────────┴──────────┐
                   │                       invalid                  valid
                   │                          │                       │
                   └──────────────┬───────────┘                       ▼
                                  ▼                            export STL + STEP
                   feed error back, retry (≤ max_attempts)            done ✓
```

## Try it without an API key

`examples/run_offline.py` uses a canned "model" so you can see the loop, executor, and validation run on real geometry — including a deliberate first-attempt failure that the loop recovers from:

```bash
python examples/run_offline.py
```

## Tests

```bash
pip install pytest
pytest                       # full suite (needs cadquery)
pytest tests/test_agent.py   # loop logic only — no OCCT needed
```

The agent/loop tests stub the model and execution, so they run fast in CI without the heavy OpenCASCADE dependency. Geometry tests auto-skip when CadQuery isn't installed.

## Security

`execute_cadquery` runs generated code in-process with a restricted `__builtins__` and a whitelisted importer. That stops *casual* mistakes but is **not** a hardened sandbox against adversarial code. `--sandbox subprocess` (with `--timeout`) isolates each attempt in a child process and kills runaway code, which is the recommended mode for untrusted models. If you expose cadsmith as a service, still run it in a container with no network and strict resource limits.

## Eval harness

`examples/eval.py` scores success-rate and attempts-to-success over a prompt set
— the project's core claim, made measurable:

```bash
python examples/eval.py --backend anthropic
python examples/eval.py --prompts my_prompts.txt --sandbox subprocess
```

## Roadmap / good first issues

- [x] `--sandbox subprocess` execution with a hard timeout
- [x] STL/STEP/AMF/3MF export format flag
- [x] A small eval harness scoring success-rate vs. number of attempts
- [ ] Render a PNG preview of each accepted model
- [ ] Multi-view image feedback (let a vision model see the result and critique it)
- [ ] Cache successful (prompt → code) pairs

PRs welcome — see [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT
