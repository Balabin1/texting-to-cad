"""Command-line entry point: ``cadsmith "a 20mm cube"``."""

from __future__ import annotations

import argparse
import sys

from .agent import CADAgent, DEFAULT_FORMATS
from .runner import SUPPORTED_FORMATS


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="cadsmith",
        description="Turn a plain-English description into a validated CadQuery model.",
    )
    p.add_argument("prompt", help="natural-language description of the part")
    p.add_argument(
        "-n", "--attempts", type=int, default=4,
        help="max self-correction attempts (default: 4)",
    )
    p.add_argument(
        "-o", "--out", default="out", help="output directory (default: out/)",
    )
    p.add_argument(
        "-f", "--format", default=",".join(DEFAULT_FORMATS),
        help=f"comma-separated export formats from {{{','.join(SUPPORTED_FORMATS)}}} "
             f"(default: {','.join(DEFAULT_FORMATS)})",
    )
    p.add_argument(
        "--backend", default="anthropic", choices=["anthropic", "openai"],
        help="built-in model backend (default: anthropic)",
    )
    p.add_argument(
        "--model", default=None,
        help="model id for the chosen backend (defaults to the backend default)",
    )
    p.add_argument(
        "--sandbox", default="inprocess", choices=["inprocess", "subprocess"],
        help="run generated code in-process (fast) or in a timed subprocess (safe)",
    )
    p.add_argument(
        "--timeout", type=float, default=30.0,
        help="per-attempt timeout in seconds for --sandbox subprocess (default: 30)",
    )
    p.add_argument(
        "--code-only", action="store_true",
        help="print the working code and skip exporting files",
    )
    p.add_argument(
        "-q", "--quiet", action="store_true", help="suppress progress logging",
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    formats = tuple(f.strip().lower() for f in args.format.split(",") if f.strip())
    unknown = [f for f in formats if f not in SUPPORTED_FORMATS]
    if unknown:
        print(
            f"error: unsupported format(s): {', '.join(unknown)} "
            f"(choose from {', '.join(SUPPORTED_FORMATS)})",
            file=sys.stderr,
        )
        return 2

    agent = CADAgent(
        max_attempts=args.attempts,
        output_dir=args.out,
        formats=formats,
        sandbox=args.sandbox,
        timeout=args.timeout,
        backend=args.backend,
        model=args.model,
        verbose=not args.quiet,
    )
    result = agent.generate(args.prompt, export=not args.code_only)

    if args.code_only:
        if result.success:
            print(result.final_code)
        else:
            print(result.summary(), file=sys.stderr)
        return 0 if result.success else 1

    print(result.summary())
    return 0 if result.success else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
