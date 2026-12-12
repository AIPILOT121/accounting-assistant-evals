"""Run the eval suite against a model or an offline baseline and write a report.

Examples:
  python run_evals.py --model baseline:naive
  python run_evals.py --model gpt-4.1-mini --prompt prompts/system_v1.md
  python run_evals.py --model gpt-4.1-mini --prompt prompts/system_v2.md
"""
import argparse
import json
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from src.baselines import BASELINES
from src.grader import grade

ROOT = Path(__file__).resolve().parent
REFERENCE_DATE = "13 December 2026"  # fixed so "last year" means the same thing on every run


def load_cases(path):
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]


def answer(model, prompt_text, question):
    if model.startswith("baseline:"):
        return BASELINES[model.split(":", 1)[1]](question)
    from src.agent import run_llm
    return run_llm(model, prompt_text, question)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, help="model name, or baseline:naive")
    ap.add_argument("--prompt", default="prompts/system_v2.md")
    ap.add_argument("--cases", default="evals/cases.jsonl")
    ap.add_argument("--only", help="run only cases whose id starts with this")
    ap.add_argument("--delay", type=float, default=0, help="seconds to wait between cases (free-tier rate limits)")
    args = ap.parse_args()

    prompt_text = (ROOT / args.prompt).read_text(encoding="utf-8").replace("{today}", REFERENCE_DATE)
    cases = [c for c in load_cases(ROOT / args.cases) if not args.only or c["id"].startswith(args.only)]

    rows, by_cat = [], defaultdict(lambda: [0, 0])
    for i, case in enumerate(cases):
        if i and args.delay and not args.model.startswith("baseline:"):
            time.sleep(args.delay)
        try:
            response, calls = answer(args.model, prompt_text, case["question"])
        except Exception as e:
            if not rows:  # first call failed: almost always setup (key, base URL, model name), not the model
                detail = getattr(e, "body", None) or getattr(getattr(e, "response", None), "text", "")
                raise SystemExit(f"API call failed before any case ran, so no report was written:\n  {e}\n  {detail}")
            response, calls = f"[error: {e}]", []
        if response.startswith("[error"):  # API problem, not a model answer: excluded from the score
            rows.append({"id": case["id"], "category": case["category"], "question": case["question"],
                         "passed": None, "problems": ["API error"], "response": response, "tool_calls": calls})
            print(f"ERROR {case['id']:<13} {response[:120]}")
            continue
        passed, problems = grade(case, response)
        by_cat[case["category"]][0] += passed
        by_cat[case["category"]][1] += 1
        rows.append({"id": case["id"], "category": case["category"], "question": case["question"],
                     "passed": passed, "problems": problems, "response": response, "tool_calls": calls})
        print(f"{'PASS' if passed else 'FAIL'}  {case['id']:<13} {'; '.join(problems)}")

    errors = [r for r in rows if r["passed"] is None]
    graded = [r for r in rows if r["passed"] is not None]
    total = sum(r["passed"] for r in graded)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    tag = args.model.replace(":", "-").replace("/", "-")
    if not args.model.startswith("baseline:"):  # baselines ignore the prompt
        tag += f"__{Path(args.prompt).stem}"
    out_dir = ROOT / "results"
    out_dir.mkdir(exist_ok=True)
    (out_dir / f"{stamp}__{tag}.jsonl").write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")

    lines = [f"# {args.model} with {args.prompt}", "",
             f"Run {stamp}. Reference date: {REFERENCE_DATE}.", "",
             f"**Overall: {total}/{len(graded)} passed**"
             + (f" ({len(errors)} cases not run because of API errors: {', '.join(r['id'] for r in errors)})" if errors else ""), "",
             "| Category | Passed |", "|---|---|"]
    lines += [f"| {cat} | {p}/{n} |" for cat, (p, n) in sorted(by_cat.items())]
    lines += ["", "## Failures", ""]
    for r in rows:
        if r["passed"] is False:
            lines += [f"### {r['id']}: {r['question']}", f"- Problems: {'; '.join(r['problems'])}",
                      f"- Response: {r['response'][:500]}", ""]
    report = out_dir / f"{stamp}__{tag}.md"
    report.write_text("\n".join(lines), encoding="utf-8")
    note = f" ({len(errors)} API errors, not counted; rerun with a larger --delay)" if errors else ""
    print(f"\n{total}/{len(graded)} passed{note}. Report: {report.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
