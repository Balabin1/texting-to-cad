"""A tiny eval harness: run cadsmith over a set of prompts and report the
success rate and how many attempts it took — the core thesis of the project
(close the loop and an unreliable one-shot becomes a reliable agent).

    # against the default Anthropic backend (needs ANTHROPIC_API_KEY)
    python examples/eval.py

    # pick a backend / model / sandbox, or your own prompt file (one per line)
    python examples/eval.py --backend openai --model gpt-4o-mini
    python examples/eval.py --prompts my_prompts.txt --sandbox subprocess
"""

from __future__ import annotations

import argparse
import sys

from cadsmith import CADAgent

DEFAULT_PROMPTS = [
    "a 20mm cube",
    "a 60x40x10mm mounting plate with four M3 corner holes",
    "a hexagonal nut, 10mm across flats, with a 6mm through hole",
    "a 30mm pulley with a 5mm bore and a v-groove",
    "a cable clip for a 6mm cable with a screw mounting hole",
    "an L-bracket, 40mm legs, 4mm thick, with two holes per leg",
]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Score cadsmith over a prompt set.")
    p.add_argument("--prompts", help="file with one prompt per line (default: built-in set)")
    p.add_argument("--backend", default="anthropic", choices=["anthropic", "openai"])
    p.add_argument("--model", default=None)
    p.add_argument("-n", "--attempts", type=int, default=4)
    p.add_argument("--sandbox", default="inprocess", choices=["inprocess", "subprocess"])
    args = p.parse_args(argv)

    if args.prompts:
        with open(args.prompts) as fh:
            prompts = [ln.strip() for ln in fh if ln.strip()]
    else:
        prompts = DEFAULT_PROMPTS

    agent = CADAgent(
        max_attempts=args.attempts,
        backend=args.backend,
        model=args.model,
        sandbox=args.sandbox,
        verbose=False,
    )

    rows = []
    n_success = 0
    attempts_on_success = []
    first_try = 0
    for prompt in prompts:
        r = agent.generate(prompt, export=False)
        rows.append((prompt, r.success, r.n_attempts))
        if r.success:
            n_success += 1
            attempts_on_success.append(r.n_attempts)
            if r.n_attempts == 1:
                first_try += 1
        status = "OK" if r.success else "FAIL"
        print(f"[{status:>4}] {r.n_attempts} attempt(s)  {prompt}")

    total = len(prompts)
    print("\n" + "=" * 60)
    print(f"prompts:            {total}")
    print(f"success rate:       {n_success}/{total} ({100 * n_success / total:.0f}%)")
    print(f"first-try success:  {first_try}/{total} ({100 * first_try / total:.0f}%)")
    if attempts_on_success:
        avg = sum(attempts_on_success) / len(attempts_on_success)
        print(f"avg attempts (wins): {avg:.2f}")
    print("=" * 60)
    return 0 if n_success == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
