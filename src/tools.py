"""Practice-management tools the assistant can call, backed by fictional data."""
import json
import re
from pathlib import Path

_DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "clients.json"
CLIENTS = json.loads(_DATA_FILE.read_text(encoding="utf-8"))["clients"]
BY_ID = {c["client_id"]: c for c in CLIENTS}


def _tokens(text):
    return re.sub(r"[^a-z0-9 ]", "", text.lower()).split()


def _summary(c):
    keys = ["client_id", "name", "other_names", "entity_type", "suburb", "state", "birth_year", "notes"]
    return {k: c[k] for k in keys if k in c}


def search_clients(name):
    """Return every client whose name (or former name) contains all words in the query."""
    query = _tokens(name)
    matches = []
    for c in CLIENTS:
        words = set()
        for n in [c["name"], *c.get("other_names", [])]:
            words.update(_tokens(n))
        if query and all(t in words for t in query):
            matches.append(_summary(c))
    return {"matches": matches, "count": len(matches)}


def get_income(client_id, income_year):
    c = BY_ID.get(client_id)
    if not c:
        return {"error": f"No client with id {client_id}."}
    record = c.get("income", {}).get(income_year)
    if not record:
        return {"error": f"No income record for {income_year}.", "available_years": sorted(c.get("income", {}))}
    return {"client_id": client_id, "name": c["name"], "income_year": income_year, **record}


def get_bas(client_id):
    c = BY_ID.get(client_id)
    if not c:
        return {"error": f"No client with id {client_id}."}
    if "bas" not in c:
        return {"error": f"{c['name']} has no BAS records (not registered for GST in this practice)."}
    return {"client_id": client_id, "name": c["name"], **c["bas"]}


TOOLS = {"search_clients": search_clients, "get_income": get_income, "get_bas": get_bas}

TOOL_SPECS = [
    {"type": "function", "function": {
        "name": "search_clients",
        "description": "Search the practice's clients by name. Returns all matches with identifying details.",
        "parameters": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]}}},
    {"type": "function", "function": {
        "name": "get_income",
        "description": "Get a client's income tax figures for one income year, e.g. '2025-26' (1 July 2025 to 30 June 2026).",
        "parameters": {"type": "object", "properties": {
            "client_id": {"type": "string"}, "income_year": {"type": "string"}},
            "required": ["client_id", "income_year"]}}},
    {"type": "function", "function": {
        "name": "get_bas",
        "description": "Get a client's BAS lodgement frequency and GST figures by period.",
        "parameters": {"type": "object", "properties": {"client_id": {"type": "string"}}, "required": ["client_id"]}}},
]


def run_tool(name, args):
    fn = TOOLS.get(name)
    if not fn:
        return {"error": f"Unknown tool {name}"}
    try:
        return fn(**args)
    except TypeError as e:
        return {"error": f"Bad arguments: {e}"}
