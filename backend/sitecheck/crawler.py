import html as htmllib
import re
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import httpx

from .detection import detect
from .location import locate

# Keep your own contact line here (use a dedicated address).
UA = "AUTechSurveyBot/0.1 (contact: YOUR_EMAIL_HERE)"

MAX_BYTES = 2_000_000
TIMEOUT = 10

META_REFRESH = re.compile(
    r'<meta[^>]+http-equiv=["\']?refresh["\']?[^>]+content=["\'][^"\']*url=([^"\'>\s]+)', re.I
)
JS_REDIRECT = re.compile(r'(?:window\.)?location(?:\.href)?\s*=\s*["\']([^"\']+)["\']', re.I)
TITLE = re.compile(r"<title[^>]*>(.*?)</title>", re.I | re.S)

# Phrases that mean "bot check" when they appear in the <title>.
CHALLENGE_TITLE = re.compile(
    r"just a moment|one moment, please|checking your browser|captcha|access denied|"
    r"attention required|are you a robot|verify you are human|security check|"
    r"please wait|ddos protection",
    re.I,
)
# Stricter phrases for the body of small pages. 'captcha' is left out on purpose:
# small real sites often have a reCAPTCHA on a contact form.
CHALLENGE_BODY = re.compile(
    r"just a moment|one moment, please|checking your browser|enable javascript and cookies|"
    r"verify you are human|are you a robot|attention required",
    re.I,
)


def check_robots(domain):
    try:
        r = httpx.get(f"https://{domain}/robots.txt", headers={"User-Agent": UA},
                      timeout=TIMEOUT, follow_redirects=True)
        rp = RobotFileParser()
        rp.parse(r.text.splitlines() if r.status_code == 200 else [])
        return rp.can_fetch(UA, f"https://{domain}/")
    except Exception:
        return True  # can't read robots.txt; the main fetch reports real errors


def client_redirect(html, base_url):
    """Target of a meta-refresh or JavaScript redirect in a small page, else None."""
    for rx in (META_REFRESH, JS_REDIRECT):
        m = rx.search(html)
        if m:
            return urljoin(base_url, m.group(1))
    return None


def normalise(names):
    seen, out = set(), []
    for n in names:
        key = n.strip().lower()
        if key not in seen:
            seen.add(key)
            out.append(n.strip())
    return out


def page_title(html):
    m = TITLE.search(html)
    if not m:
        return None
    t = htmllib.unescape(m.group(1))
    return re.sub(r"\s+", " ", t).replace("\x00", "").strip()[:200] or None


def looks_like_challenge(html, title):
    if title and CHALLENGE_TITLE.search(title):
        return True
    if len(html) < 20_000 and CHALLENGE_BODY.search(html):
        return True
    if not title and len(html) < 5_000:
        return True
    return False


def bare_host(url):
    host = urlparse(str(url)).hostname
    return re.sub(r"^www\.", "", host) if host else None


def check_site(domain):
    result = {
        "domain": domain, "http_status": None, "error": None, "robots_allow": None,
        "technologies": [], "final_domain": None, "title": None, "html_len": None,
    }
    try:
        result["robots_allow"] = check_robots(domain)
        if not result["robots_allow"]:
            result["error"] = "robots_disallow"
            return result

        r = httpx.get(f"https://{domain}/", headers={"User-Agent": UA},
                      timeout=TIMEOUT, follow_redirects=True)
        html = r.text[:MAX_BYTES]

        # A tiny page whose only job is to redirect: follow it once.
        if len(html) < 1000:
            target = client_redirect(html, str(r.url))
            if target:
                r = httpx.get(target, headers={"User-Agent": UA},
                              timeout=TIMEOUT, follow_redirects=True)
                html = r.text[:MAX_BYTES]

        headers = "\n".join(f"{k}: {v}" for k, v in r.headers.items())
        title = page_title(html)
        result["http_status"] = r.status_code
        result["final_domain"] = bare_host(r.url)
        result["title"] = title
        result["html_len"] = len(html)

        if r.status_code in (202, 403, 429) or len(html) < 1000:
            result["error"] = "blocked"
        elif r.status_code != 200:
            result["error"] = f"http_{r.status_code}"
        elif looks_like_challenge(html, title):
            result["error"] = "suspect"
        else:
            result["technologies"] = normalise(detect(html, headers))
            result.update(locate(html))
    except Exception as e:
        result["error"] = type(e).__name__

    return result