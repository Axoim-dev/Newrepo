import json, re
from pathlib import Path

DATA = Path(__file__).parent / "data" / "technologies"

def _as_list(v):
    return v if isinstance(v, list) else [v]

def _compile(p):
    try:
        return re.compile(str(p).split("\\;")[0], re.I)
    except re.error:
        return None

def _load():
    techs = {}
    for f in DATA.glob("*.json"):
        techs.update(json.loads(f.read_text(encoding="utf-8")))
    compiled = {}
    for name, d in techs.items():
        c = {"implies": [i.split("\\;")[0] for i in _as_list(d.get("implies", []))]}
        c["html"] = [x for x in map(_compile, _as_list(d.get("html", []))) if x]
        c["script"] = [x for x in map(_compile, _as_list(d.get("scriptSrc", []))) if x]
        c["meta"] = {k.lower(): _compile(v) for k, v in d.get("meta", {}).items() if isinstance(v, (str, list))}
        c["headers"] = {k.lower(): _compile(v) for k, v in d.get("headers", {}).items() if isinstance(v, str)}
        compiled[name] = c
    return compiled

RULES = _load()   # runs once at import