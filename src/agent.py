"""Run one question through a model with tool calling.

Works with any OpenAI-compatible endpoint (OpenAI, OpenRouter, Gemini's OpenAI
endpoint, a local Ollama server). Set OPENAI_API_KEY and, if needed, OPENAI_BASE_URL.
"""
import json
import time

from .tools import TOOL_SPECS, run_tool

RETRY_WAITS = [10, 20, 40, 60, 60]  # seconds; free tiers allow only a few requests a minute


def _create(client, **kwargs):
    from openai import RateLimitError

    for wait in RETRY_WAITS:
        try:
            return client.chat.completions.create(**kwargs)
        except RateLimitError:
            print(f"      rate limited, waiting {wait}s...")
            time.sleep(wait)
    return client.chat.completions.create(**kwargs)  # last try; raises if still limited


def run_llm(model, system_prompt, question, max_turns=8):
    from openai import OpenAI  # imported here so offline baselines need no extra package

    client = OpenAI()
    messages = [{"role": "system", "content": system_prompt}, {"role": "user", "content": question}]
    calls = []
    for _ in range(max_turns):
        resp = _create(client, model=model, messages=messages, tools=TOOL_SPECS)
        msg = resp.choices[0].message
        if not msg.tool_calls:
            return msg.content or "", calls
        messages.append({
            "role": "assistant",
            "content": msg.content,
            "tool_calls": [tc.model_dump() for tc in msg.tool_calls],
        })
        for tc in msg.tool_calls:
            args = json.loads(tc.function.arguments or "{}")
            result = run_tool(tc.function.name, args)
            calls.append({"tool": tc.function.name, "args": args})
            messages.append({"role": "tool", "tool_call_id": tc.id, "content": json.dumps(result)})
    return "[stopped: too many tool calls]", calls
