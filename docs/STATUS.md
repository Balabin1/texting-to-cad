# Status

> The baton between sessions. Updated at the end of every session (`/wrap-up`). Keep it short.

## Now

- **Milestone:** M00 Taste (`docs/milestones/M00.md`)
- **Branch:** `m00-taste` (default branch is `master`, not `main`; owner's choice)
- **Current task:** T5, first part by hand (YOU). Agent writes `tests/m00/test_plate.py` first.
- **Next:** T6 (viewer + STEP into SolidWorks/Onshape).

## Done

- T1: cadsmith @ `1a2d430` imported, then moved into `cadsmith/` at the owner's request
  (unchanged, byte-identical). See `docs/decisions/0001-copy-cadsmith.md`.
- T4: pushed `master` and `m00-taste` to the existing private repo
  `github.com/Balabin1/texting-to-cad` (owner's choice over creating `texting-and-cad`).
- T2: root `pyproject.toml` (Python 3.12, uv-managed), build123d 0.13.0, ocp-vscode 4.1.0,
  dev: pytest, ruff. pytest and ruff skip `cadsmith/` (it has its own project and deps).
  cadquery is **not** in the root env.
- T3: owner wrote `.gitignore` and the gitleaks hook; agent fixed the hook's missing exec bit,
  un-ignored `.env.example`, unanchored `__pycache__/`, added `--redact`. Hook verified to
  block a fake Anthropic key.
- Planning session (2026-10-05 → 2026-10-09): vision, CLAUDE.md, milestone files, reviewer
  agent, slash commands, settings.

## Open questions

- For M01: a dry-run resolve of cadquery 2.7.0 + build123d 0.13.0 "succeeds", but pulls two
  kernels, `cadquery-ocp` 7.8.1 and `cadquery-ocp-novtk` 8.0.1, which both provide the `OCP`
  module. One would likely overwrite the other. Not tested at runtime. Owner decides in M01.
- `uv` is set via `../mise.toml` (outside the repo), so it only works under
  `~/Projects/text_to_CAD/`. Fine for now; `mise use -g uv` would make it global.

## Proposed (ideas for later; not to be done without approval)

- `M02.md` acceptance check `grep -ri cadquery src/ tests/` should become
  `grep -ri cadquery cadsmith/src/ cadsmith/tests/` after the move into `cadsmith/`.

## Log

| Date | Session summary |
|---|---|
| 2026-10-09 | Repo scaffold drafted by the planning session. |
