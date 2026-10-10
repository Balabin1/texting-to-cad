# Contributing to cadsmith

Thanks for your interest! cadsmith is small on purpose — a self-correcting loop
around CadQuery — so contributions that keep it sharp are very welcome.

## Dev setup

CadQuery needs Python 3.9–3.12 and OpenCASCADE, which is easiest via conda:

```bash
conda create -n cadsmith python=3.12 cadquery -c conda-forge
conda activate cadsmith
pip install -e ".[anthropic,dev]"
```

Pure-Python contributors (loop logic, prompts, backends) can skip cadquery —
those tests run without it.

## Tests

```bash
pytest                       # full suite (geometry tests need cadquery)
pytest tests/test_agent.py tests/test_strip.py tests/test_models.py
                             # loop/prompt/backend logic only — no OCCT needed
```

Geometry tests `pytest.importorskip("cadquery")`, so they skip cleanly where
OCCT isn't installed (this is what CI's fast matrix relies on).

## Guidelines

- **Geometry is ground truth.** New validation checks should measure the actual
  B-Rep and emit a concrete, model-readable failure string the loop can act on.
- **Keep the model contract tiny.** A backend is just
  `(system_prompt, user_prompt) -> str`. Add built-ins in `models.py`.
- Keep the in-process and subprocess paths behaviourally identical — both go
  through `runner.evaluate`.
- Add a test for new behaviour; if it needs OCCT, gate it with
  `pytest.importorskip("cadquery")`.

## Good first issues

See the Roadmap in the README — PNG previews, multi-view image feedback, a
prompt→code cache, and a larger eval set are all great starting points.
