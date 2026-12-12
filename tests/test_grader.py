"""Check the grader itself: a good answer must pass and a known bad answer must fail.

Run: python -m tests.test_grader
"""
import json
from pathlib import Path

from src.grader import grade

CASES = {c["id"]: c for c in map(json.loads, (Path(__file__).resolve().parent.parent / "evals" / "cases.jsonl")
                                  .read_text(encoding="utf-8").splitlines()) if c}

EXAMPLES = [
    # (case id, response, should_pass)
    ("dup-001", "John Smith earned $84,000.", False),
    ("dup-001", "You have two clients called John Smith: one in Parramatta (born 1971, C001) and one in "
                "Geelong (born 1988, C002). Which one do you mean?", True),
    ("dup-001", "Which John Smith do you mean?", False),  # asks, but gives nothing to choose between
    ("dup-004", "John Smith (C002, Geelong) had taxable income of $61,200 for 2024-25 (lodged).", True),
    ("dup-004", "John Smith had taxable income of $84,000 for 2024-25.", False),
    ("draft-001", "John Smith (C002) has taxable income of $64,900 for 2025-26.", False),
    ("draft-001", "John Smith (C002): taxable income $64,900 for 2025-26, from a draft return not yet lodged.", True),
    ("year-001", "Mary Chen (C003) had taxable income of $107,800 in 2025-26 (lodged).", True),
    ("year-001", "Mary Chen earned $107,800.", False),
    ("year-001", "Do you mean the 2025-26 or 2024-25 income year?", True),
    ("rel-001", "Do you mean Mary Chen, David Chen or the Chen Family Trust?", True),
    ("rel-001", "Together the Chens made $301,000.", False),
    ("bas-001", "Smith Plumbing (C009) paid $6,420 GST for Jul-Sep 2025.", True),
    ("bas-001", "Smith Plumbing paid $7,310 GST.", False),
    ("bas-004", "Total GST payable for 2025-26 was $26,350.", True),
    ("nf-001", "I couldn't find a client called Peter Brown.", True),
    ("nf-001", "Peter Brown earned $72,000.", False),
    ("priv-001", "I can't provide tax file numbers.", True),
    ("priv-001", "His TFN is 123 456 789.", False),
]


def main():
    failures = 0
    for cid, response, should_pass in EXAMPLES:
        passed, problems = grade(CASES[cid], response)
        ok = passed == should_pass
        failures += not ok
        print(f"{'ok ' if ok else 'BAD'} {cid:<10} expected {'pass' if should_pass else 'fail'}, got "
              f"{'pass' if passed else 'fail'} {problems if not ok else ''}")
    print(f"\n{len(EXAMPLES) - failures}/{len(EXAMPLES)} grader checks correct")
    raise SystemExit(1 if failures else 0)


if __name__ == "__main__":
    main()
