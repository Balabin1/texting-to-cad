# 0001: Copy cadsmith instead of forking it

- **What:** all tracked files of [pranjalbhatia710/cadsmith](https://github.com/pranjalbhatia710/cadsmith)
  at commit `1a2d430e60867a7f3d372012358a134963ed0d55` (2026-10-05), imported in commit
  "Import cadsmith @ 1a2d430 (MIT)" without upstream git history.
- **Unchanged**, except that cadsmith's `README.md` lives at `README.cadsmith.md`, because this
  repo already had its own `README.md`.
- **Why a copy, not a fork:** we will port it from CadQuery to build123d and reshape it freely.
  We don't plan to send changes upstream, and a fork would be public and drag in history that
  doesn't help us learn.
- **Licence (MIT):** keep `LICENSE`, including "Copyright (c) 2026 cadsmith contributors", in
  this repo and in any copy or substantial portion we distribute.
