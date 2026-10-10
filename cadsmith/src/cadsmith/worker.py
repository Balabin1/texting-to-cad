"""Subprocess worker: read an evaluation request as JSON on stdin, run it,
write the result as JSON on stdout. Invoked as ``python -m cadsmith.worker``
by :func:`cadsmith.runner.evaluate_subprocess`.
"""

from __future__ import annotations

import json
import sys

from .runner import evaluate, result_to_dict


def main() -> int:
    payload = json.load(sys.stdin)
    res = evaluate(
        payload["code"],
        min_volume=payload.get("min_volume", 1.0),
        max_dim=payload.get("max_dim", 10000.0),
        export=payload.get("export") or None,
    )
    sys.stdout.write(json.dumps(result_to_dict(res)))
    sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
