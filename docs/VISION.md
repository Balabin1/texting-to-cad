# texting-and-cad — Vision

> The brief for every session working in this repo. Written during planning (2026-10-05 → 2026-10-09).
> Changes to this file need the owner's explicit approval.

## 1. What this project is

A **learning project**. The owner wants to understand, by building, how an AI text-to-CAD
harness works: a language model turns a plain-English description into code, the code
builds a 3D solid, the solid is checked, and failures are fed back until the part is right.

The result should be a working harness, but **the real product is the owner's understanding.**
A feature the agent builds and the owner doesn't understand is a failure, even if the tests pass.

## 2. Who the owner is

- A mechanical CAD user (SolidWorks, Onshape) who is comfortable with Python.
- Wants explanations with context; assume a weaker background in AI/agent internals and in
  code-CAD, and a stronger one in mechanical design.
- Writes **most of the code themselves** (expected total: a few thousand lines).
- Budget: 10–20 hours per week. Momentum matters: every milestone needs visible wins, and
  the feeling of having learned something is a requirement, not a nicety.

## 3. Constraints

| Constraint | Detail |
|---|---|
| Language | Python (3.12), managed with `uv` |
| CAD | Code-CAD with **build123d** (OpenCASCADE B-rep kernel). Native SolidWorks/Onshape feature trees are *not* needed; STEP export is enough. |
| LLM providers | **Provider-agnostic.** (1) Anthropic API (Claude). (2) Qwen/Qwen3.8-27B served by vLLM (OpenAI-compatible API) on the owner's H100 server, reached over VPN/internet with an API key. |
| Interface | Terminal (foot, often inside tmux). A viewer is welcome only if it adds little code. |
| Complexity | Lean. Few dependencies. No frameworks that hide what is being learned. |
| Repo | Private GitHub repo `texting-and-cad`. |
| Out of scope | Fine-tuning models. SolidWorks automation. Onshape as a backend. |

## 4. Starting point

The harness starts as a **copy (not a GitHub fork)** of
[pranjalbhatia710/cadsmith](https://github.com/pranjalbhatia710/cadsmith) (MIT licence, about
1,200 lines). cadsmith asks an LLM for CadQuery code, runs it, checks the geometry
(executes, volume, bounding box, contains a solid, BRepCheck validity, watertight), and retries
with the exact failure as feedback. It already has Anthropic and OpenAI-compatible backends.

The MIT licence requires keeping its `LICENSE` text and copyright line; the README credits it.

## 5. Architecture decisions (short reasons; details in `docs/decisions/`)

1. **build123d over CadQuery**: actively developed, named joints for assemblies, plainer
   Python that LLMs handle well, and most 2026 agent tooling targets it. (CadQuery's dataset
   advantage only matters for fine-tuning, which is out of scope.)
2. **Own provider adapter (about 150 lines) over LiteLLM/pydantic-ai**: writing it teaches how the
   Anthropic and OpenAI APIs differ (tool calls, images, thinking output). Also, LiteLLM's PyPI
   credentials were compromised in March 2026.
3. **Qwen in FP8** (`Qwen/Qwen3.8-27B-FP8`): fits one H100 with room for long context.
   Qwen3.8 accepts images, which the evaluator will need.
4. **Viewer**: `ocp_vscode` in standalone mode (browser) for interactive 3D; PNG renders
   (pyvista, offscreen) shown inline in the terminal (sixel) and fed to vision models.
5. **Second backend, if ever needed for assemblies**: FreeCAD (Linux, Python, joint solver).
   Not before M09.

## 6. Milestones

Each milestone is about one week (some may stretch to two) and has its own file in
`docs/milestones/`. M00–M03 are detailed up front; later ones are detailed when reached,
because what is learned earlier will change them.

| # | Milestone | Owner can say afterwards… |
|---|---|---|
| M00 | Taste: set up the repo, model a part by hand in build123d, view it | "I know how B-rep geometry and build123d work, and what good output looks like." |
| M01 | Read and run cadsmith with Claude; write a walkthrough | "I understand an agent loop end to end." |
| M02 | Port cadsmith from CadQuery to build123d; expand the checks | "I changed the harness and it still works." |
| M03 | Own provider adapter; bring Qwen up | "I know how the two APIs differ, and my own GPU is designing parts." |
| M04 | Renders: multi-view PNGs inline in the terminal, fed back to the model | "The model can now see its work." |
| M05 | Benchmark: about 10 prompts with checkable specs, scored for Claude and Qwen | "I have numbers, and I can watch them improve." |
| M06 | Criteria agent: a conversation that produces a structured design spec | First "eventual" feature |
| M07 | Independent evaluator agent that scores the result against the spec | Second "eventual" feature |
| M08 | Engineering-context input | Third "eventual" feature |
| M09+ | Multi-part assemblies with build123d joints (ideas from Multi-Agent-CAD); FreeCAD optional | The long-term goal |

## 7. How work happens here

- **The owner writes the code; the agent is tutor, test-writer and reviewer.** Each task in a
  milestone file is tagged **YOU**, **PAIR** or **AGENT** (see `CLAUDE.md`).
- **Tests first.** For YOU and PAIR tasks the agent writes failing tests that define "done";
  the owner writes code until they pass.
- **Three review layers:** automatic checks (tests, lint, secret scan) → the `reviewer`
  subagent (fresh context, reviews against the milestone file) → the owner's sign-off at the
  milestone gate.
- **Sessions are short and pass a baton through files.** Nothing important lives only in a
  chat. `docs/STATUS.md` says where things stand; git history says what changed.

## 8. Reference projects (for ideas, not dependencies)

Facts from a survey on 2026-10-05; re-check before relying on them.

- [CADSmith (jabarkle)](https://github.com/jabarkle/CADSmith): planner, coder, executor,
  validator and refiner agents, plus a vision judge on 3-view renders. **No licence: copy ideas,
  never code.** Relevant to M04, M06 and M07.
- [build123d-mcp (pzfreo)](https://github.com/pzfreo/build123d-mcp), Apache-2.0: measure,
  render and verify-against-spec tool designs. Relevant to M02 and M05.
- [agentcad (jdilla1277)](https://github.com/jdilla1277/agentcad), Apache-2.0: JSON metrics and
  version diffs.
- [Multi-Agent-CAD (Pan-Chera)](https://github.com/Pan-Chera/Multi-Agent-CAD), MIT: assembly
  planning and mating. Relevant to M09.
- [text-to-cad (earthtojake)](https://github.com/earthtojake/text-to-cad), MIT: Claude Code skills;
  a good look at polished output. Relevant to M00.
- CADPrompt / CADCodeVerify, Text2CAD, Query2CAD: evaluation ideas and metrics for M05 and M07.
