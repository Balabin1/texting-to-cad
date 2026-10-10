# 0001: Copy cadsmith instead of forking it

- **What:** all tracked files of [pranjalbhatia710/cadsmith](https://github.com/pranjalbhatia710/cadsmith)
  at commit `1a2d430e60867a7f3d372012358a134963ed0d55` (2026-10-05), imported in commit
  "Import cadsmith @ 1a2d430 (MIT)" without upstream git history.
- **Where:** everything lives in `cadsmith/`, byte-identical to upstream (moved there in a
  follow-up commit). The repo will hold more than the harness, so cadsmith's files, and its
  `pyproject.toml` and `.gitignore`, must not mix with the rest. `cadsmith/.github/` is inert
  there; it's kept only as a reference.
- **Why a copy, not a fork:** we will port it from CadQuery to build123d and reshape it freely.
  We don't plan to send changes upstream, and a fork would be public and drag in history that
  doesn't help us learn. From M02 on, `cadsmith/` is "the harness, derived from cadsmith", and
  the SHA above is the baseline for any diff against upstream.
- **Licence (MIT):** keep `cadsmith/LICENSE`, including "Copyright (c) 2026 cadsmith
  contributors", next to the code it covers and in any copy or substantial portion we
  distribute.
