"""Offline baselines, so the harness can be run and checked without an API key.

`naive` reproduces the failure from the job ad on purpose: it takes the first
matching client, assumes a year, and answers confidently.
"""
import re

from .tools import CLIENTS, get_bas, get_income


def naive(question):
    q = question.lower()
    client = None
    for c in CLIENTS:
        names = [c["name"], *c.get("other_names", [])]
        first_names = [n.split()[0] for n in names]
        if any(n.lower() in q for n in names) or any(re.search(rf"\b{f.lower()}\b", q) for f in first_names):
            client = c
            break
    if client is None:
        return "I couldn't find that client.", []

    if "gst" in q or "bas" in q:
        bas = get_bas(client["client_id"])
        if "error" in bas:
            return bas["error"], []
        last = bas["periods"][-1]
        return f"{client['name']} paid ${last.get('gst_payable', 0):,} GST.", []

    year = "2024-25" if "2024-25" in q else "2025-26"
    rec = get_income(client["client_id"], year)
    if "error" in rec:
        return "No figures on file.", []
    return f"{client['name']} earned ${rec.get('taxable_income', 0):,}.", []


BASELINES = {"naive": naive}
