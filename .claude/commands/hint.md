---
description: Get help on the current task without being handed the solution
argument-hint: "[ladder | full]"
---

The owner wants help with the current task. Mode: "$ARGUMENTS".

First look at their current code and the latest test output (run the task's tests) so the help
fits where they actually are.

- **(empty), default**: one direct, targeted hint. Name the specific thing to look at (file,
  function, build123d class, line of the failing test) and the key idea. No implementation code.
  A one-line API example is fine if the problem is syntax.
- **`ladder`**: graded hints. Give only the next step, then stop and wait:
  1. where to look,
  2. the concept,
  3. a sketch of the approach (pseudocode, not Python).

  If earlier ladder steps were already given this session, give the next one.
- **`full`**: the owner explicitly wants the solution. Write it, then explain it line by line,
  and point out the one idea they should remember. Note in `docs/STATUS.md` that this part was
  agent-written.
