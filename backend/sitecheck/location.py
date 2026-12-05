import re
from collections import Counter

TEL = re.compile(r'href=["\']tel:([+\d\s()\-.%]+)["\']', re.I)
PHONE = re.compile(
    r'(?<![\d])(?:\+61[\s\-]?\(?0?\)?[\s\-]?([2378])|\(?0([2378])\)?)[\s\-]?(\d)\d{3}[\s\-]?\d{4}(?![\d])'
)
STATE_PC = re.compile(
    r'\b(WA|NSW|VIC|QLD|SA|TAS|ACT|NT|Western Australia|New South Wales|Victoria|Queensland|South Australia|Tasmania|Northern Territory)\b[\s,]+(\d{4})\b',
    re.I,
)
CODES = {"WESTERN AUSTRALIA": "WA", "NEW SOUTH WALES": "NSW", "VICTORIA": "VIC", "QUEENSLAND": "QLD",
         "SOUTH AUSTRALIA": "SA", "TASMANIA": "TAS", "NORTHERN TERRITORY": "NT"}

RANGES = {
    "WA": [(6000, 6797), (6800, 6999)],
    "NSW": [(1000, 2599), (2619, 2899), (2921, 2999)],
    "ACT": [(200, 299), (2600, 2618), (2900, 2920)],
    "VIC": [(3000, 3999), (8000, 8999)],
    "QLD": [(4000, 4999), (9000, 9999)],
    "SA": [(5000, 5999)],
    "TAS": [(7000, 7999)],
    "NT": [(800, 999)],
}

# Single-state guesses from the area code (02 also covers ACT, 03 also TAS).
AREA_STATE = {"02": "NSW", "03": "VIC", "07": "QLD"}

DOTTED = re.compile(r'\bN\.S\.W\.?|\bW\.A\.(?=[\s,]*\d{4})', re.I)

JSONLD = re.compile(
    r'"postalCode"\s*:\s*"(\d{4})"[^}]*?"addressRegion"\s*:\s*"([A-Za-z ]+)"|'
    r'"addressRegion"\s*:\s*"([A-Za-z ]+)"[^}]*?"postalCode"\s*:\s*"(\d{4})"',
    re.I | re.S,
)
PHONE_ALT = re.compile(r'(?<![\d])\(61\s?([2378])\)[\s\-]?(\d)\d{3}[\s\-]?\d{4}(?![\d])')


def _valid(st, pc):
    return st in RANGES and any(lo <= int(pc) <= hi for lo, hi in RANGES[st])


def _undot(t):
    return DOTTED.sub(lambda m: "NSW" if m.group(0).upper().startswith("N") else "WA", t)


def phone_info(html: str):
    candidates = [m.group(1).replace("%20", " ") for m in TEL.finditer(html)] + [html]
    for c in candidates:
        m = PHONE.search(c)
        if m:
            return "0" + (m.group(1) or m.group(2)), m.group(3)
    return None, None


def state_postcodes(html: str):
    text = _undot(html)
    found = []                                   # visible text first, then structured data
    for m in STATE_PC.finditer(text):
        st = CODES.get(m.group(1).upper(), m.group(1).upper())
        if _valid(st, m.group(2)):
            found.append((st, m.group(2)))
    for m in JSONLD.finditer(text):
        pc = m.group(1) or m.group(4)
        st = (m.group(2) or m.group(3)).strip().upper()
        st = CODES.get(st, st)
        if _valid(st, pc):
            found.append((st, pc))
    if not found:
        return None, []
    ranked = Counter(st for st, _ in found).most_common()
    state = ranked[0][0] if len(ranked) == 1 or ranked[0][1] > ranked[1][1] else found[0][0]
    pcs = []
    for st, pc in found:
        if st == state and pc not in pcs:
            pcs.append(pc)
    return state, pcs


def locate(html: str):
    area, digit = phone_info(html)
    state, postcodes = state_postcodes(html)
    source = "page" if state else None
    if not state and area:
        if area in AREA_STATE:
            state, source = AREA_STATE[area], "phone"
        elif area == "08" and digit in ("6", "9"):
            state, source = "WA", "phone"
    return {"phone_hint": area, "state": state, "postcodes": postcodes, "state_source": source}