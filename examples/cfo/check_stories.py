#!/usr/bin/env python3
"""Check each recorded answer against the six stories planted in the data.

    .venv/bin/python examples/cfo/check_stories.py

A plain keyword check: does the answer name the thing at all? It cannot tell
a good explanation from a bad one, so read results/transcript.md for that.
It is here to make one question cheap to answer: did the agent find it?
Writes results/story_checks.json.
"""
import json
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent

STORIES = {
    "bracken_price_rise": r"bracken",
    "corvid_slow_paying": r"corvid",
    "intercompany_removed": r"fernhill canada|intercompany|inter-company",
    "duplicate_software": r"cindral|halberd|software",
    "may_travel_spike": r"travel",
    "credit_line_and_interest": r"credit line|line of credit|revolver|interest",
}


def main() -> None:
    steps = json.loads((HERE / "results" / "steps.json").read_text())
    out = []
    for s in steps:
        if s["kind"] not in ("task", "fresh"):
            continue
        text = s["answer"].lower()
        found = {k: bool(re.search(p, text)) for k, p in STORIES.items()}
        out.append({"n": s["n"], "name": s["name"], "found": found, "score": sum(found.values()),
                    "of": len(STORIES)})
        missing = [k for k, v in found.items() if not v]
        print(f"{s['n']:02d} {s['name']:<22} {sum(found.values())}/{len(STORIES)}"
              + (f"  missing: {', '.join(missing)}" if missing else ""))
    (HERE / "results" / "story_checks.json").write_text(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
