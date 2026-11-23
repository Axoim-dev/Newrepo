import re
from .rules import RULES

SCRIPT_SRC = re.compile(r'<script[^>]+src=["\']([^"\']+)["\']', re.I)
META_TAG = re.compile(r"<meta\s[^>]*>", re.I)
ATTR_NAME = re.compile(r'(?:name|property)=["\']([^"\']+)["\']', re.I)
ATTR_CONTENT = re.compile(r'content=["\']([^"\']*)["\']', re.I)


def _parse_headers(headers: str) -> dict:
    out = {}
    for line in headers.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            out[k.strip().lower()] = v.strip()
    return out


def _parse_meta(html: str) -> dict:
    out = {}
    for tag in META_TAG.findall(html):
        n, c = ATTR_NAME.search(tag), ATTR_CONTENT.search(tag)
        if n and c:
            out[n.group(1).lower()] = c.group(1)
    return out


def detect(html: str, headers: str) -> list[str]:
    scripts = SCRIPT_SRC.findall(html)
    metas = _parse_meta(html)
    hdrs = _parse_headers(headers)
    found = set()

    for name, r in RULES.items():
        hit = (
            any(p.search(html) for p in r["html"] if p.pattern)
            or any(p.search(s) for p in r["script"] if p.pattern for s in scripts)
            or any(k in metas and p and p.search(metas[k]) for k, p in r["meta"].items())
            or any(k in hdrs and p and p.search(hdrs[k]) for k, p in r["headers"].items())
        )
        if hit:
            found.add(name)

    for name in list(found):                 # one level of "implies"
        found.update(i for i in RULES[name]["implies"] if i in RULES)
    return sorted(found)