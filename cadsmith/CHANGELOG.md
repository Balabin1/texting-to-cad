# Changelog

All notable changes to cadsmith are documented here. The format is loosely
based on [Keep a Changelog](https://keepachangelog.com/).

## [0.2.0]

### Added
- **Subprocess sandbox** (`--sandbox subprocess`) that runs generated code in a
  child process with a hard `--timeout`, so an infinite loop or a hard crash in
  hallucinated code can't hang or kill the agent.
- **Configurable export formats** (`--format stl,step,amf,3mf`, default
  `stl,step`); `GenerationResult.exports` maps format → path.
- **Built-in OpenAI backend** (`--backend openai`, `openai_model_fn`) alongside
  Anthropic, plus `get_model_fn(backend, model)` and any OpenAI-compatible
  `base_url`.
- `runner.evaluate` / `evaluate_subprocess` — execute → validate → export as one
  reusable, serializable step.
- `examples/eval.py` — a small harness scoring success-rate and attempts over a
  prompt set.
- Sharper system prompt with an explicit "common mistakes" section.

### Changed
- The agent loop now goes through `runner.evaluate`, making in-process and
  sandboxed execution interchangeable.
- `GenerationResult.stl_path` / `.step_path` are now convenience properties over
  `.exports`.

## [0.1.0]

### Added
- Initial release: self-correcting `CADAgent` loop, `execute_cadquery`,
  `validate_shape` (volume / bbox / solid / OCCT validity / watertight), the
  Anthropic backend, CLI, offline example, and tests.
