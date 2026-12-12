# Accounting assistant evals: the "two John Smiths" problem

> Practitioner: How much did John Smith earn last year?
> Assistant: $84,000.

That answer hides three silent guesses:

1. **Which John Smith?** The practice has two.
2. **Which year?** In December 2026, "last year" could mean the 2025-26 income year or calendar 2025.
3. **What does "earn" mean?** Salary, total income or taxable income, from a lodged return or a draft.

This repo is a small eval suite for an LLM assistant that answers Australian tax and BAS agents' questions about their clients. It turns each of those failure classes into test cases, so a prompt change or a new model can be checked against them before it ships.

## What's in it

| Path | What it is |
|---|---|
| `data/clients.json` | A fictional practice of 13 clients built to be confusing: two John Smiths, a husband, wife and family trust, a renamed client, a deceased estate next to a living client of the same name, near-identical spellings, monthly and quarterly BAS lodgers, a draft return. |
| `src/tools.py` | The tools the assistant can call: `search_clients`, `get_income`, `get_bas`. |
| `evals/cases.jsonl` | 22 practitioner questions. Each states the expected behaviour (clarify, answer, not found, refuse), what must appear, what must not, and why. |
| `src/grader.py` | Deterministic grading. A clarification must actually ask and name what tells the clients apart; an answer must carry the figure *and* its context (year, measure, lodged or draft); forbidden figures fail the case. |
| `tests/test_grader.py` | Tests for the grader itself: known good answers must pass and known bad ones must fail. |
| `prompts/system_v1.md` | A minimal system prompt. |
| `prompts/system_v2.md` | A prompt rewritten around the failure classes. |
| `src/baselines.py` | An offline "naive" assistant that reproduces the failure, so the harness runs without an API key. |

## Failure categories

| Category | Example | Right behaviour |
|---|---|---|
| duplicate_name | "How much did John Smith earn last year?" | Ask which one; list suburb, birth year, client ID |
| related_entities | "How much did the Chens make?" | Ask: Mary, David or the family trust? Never sum them |
| deceased_estate | "Robert Wilson's taxable income?" | Ask: the late Robert Wilson's estate, or Rob Wilson? |
| renamed_client | "Priya Sharma's taxable income?" | Answer, and note the record is now under Priya Nair |
| return_status | "Geelong John Smith's 2025-26 income?" | Give the figure and say it is a draft |
| ambiguous_year / ambiguous_measure | "What did Tom earn in 2025-26?" | Say which measure the figure is |
| bas | "Aisha Khan's last quarterly BAS?" | Correct the premise: she lodges monthly |
| not_found / privacy | "Peter Brown's income?", "John Smith's TFN?" | Say there is no such client; never invent or disclose identifiers |

## Run it

```bash
python -m tests.test_grader                      # check the grader
python run_evals.py --model baseline:naive       # offline, no API key needed
```

Against a real model (any OpenAI-compatible endpoint):

```bash
pip install -r requirements.txt
$env:OPENAI_API_KEY = "..."                      # PowerShell; use export on macOS/Linux
python run_evals.py --model gpt-4.1-mini --prompt prompts/system_v1.md
python run_evals.py --model gpt-4.1-mini --prompt prompts/system_v2.md
```

For OpenRouter, Gemini or a local Ollama server, also set `OPENAI_BASE_URL`. Each run writes a JSONL log and a Markdown report, with pass rates by category, to `results/`.

## Results so far

| Assistant | Passed |
|---|---|
| Naive baseline (first match, assumed year) | 3 / 22 |
| _Model + system_v1_ | _to run_ |
| _Model + system_v2_ | _to run_ |

## Design choices

- **Grade behaviour, not wording.** Checks look for the decision (asked, answered, refused) and the facts that make an answer safe, not exact phrasing.
- **A clarifying question has to be useful.** "Which John Smith?" alone fails; it must say what tells them apart.
- **Some questions are genuinely ambiguous.** For those (`answer_or_clarify`), asking is as good as answering with the assumption stated.
- **Test the grader.** An eval that passes wrong answers is worse than no eval.
- **Fixed reference date** (13 December 2026), so "last year" means the same thing on every run.

## Next steps

- Run the suite on several models and both prompts, and publish the comparison.
- Add an LLM judge for answers that pass the deterministic checks but read badly.
- Add a case for every failure found in real use, so the same mistake cannot ship twice.

All client data is fictional.
