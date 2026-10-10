---
description: Start the next (or a named) task of the current milestone
argument-hint: "[task id, e.g. T5]"
---

Start a task. Task requested: "$ARGUMENTS" (if empty, use the current task in `docs/STATUS.md`).

1. Read `docs/STATUS.md` and the current milestone file. Find the task and its tag.
2. Make sure you are on the milestone branch and the working tree is clean. If not, say so and
   stop.
3. Then, by tag:
   - **AGENT**: say in two lines what you will do, do it, run the relevant checks, and explain
     briefly what you did and why. Commit when the owner agrees.
   - **YOU / PAIR**:
     a. Explain the concept the task needs, briefly, with context (tie it to SolidWorks or
        Onshape where possible). Point to the exact files or docs to read.
     b. Write the failing tests that encode the task's done-criteria. Derive expected numbers in
        comments.
     c. Run them and show that they fail for the right reason.
     d. Hand over: "Your turn. Files to edit: … Run: … `/hint` if stuck."
     e. Do **not** write the implementation.
4. Update "Current task" in `docs/STATUS.md`.
