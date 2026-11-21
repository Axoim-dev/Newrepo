import httpx
from urllib.robotparser import RobotFileParser
from .detection import detect

UA = "AUTechSurveyBot/0.1 (contact: cocomelom.jj13@gmail.com)"

def check_robots(domain):
    try:
        r = httpx.get(url=f"https://{domain}/robots.txt", headers={"User-Agent": UA}, timeout=10, follow_redirects=True)
        rp = RobotFileParser()
        rp.parse(r.text.splitlines() if r.status_code == 200 else [])
        return rp.can_fetch(UA, f"https://{domain}/")
    except Exception:
        return True
def check_site(domain):
    result = {"domain":domain, "http_status":None, "error":None, "technologies":[]}
    try:
        if not check_robots(domain):
            result["error"] = "Robots disallow"
            return result

        r = httpx.get(f"https://{domain}/", headers={"User-Agent":UA},
                       timeout=10, follow_redirects=True)
        result["http_status"] = r.status_code
        if r.status_code == 200:
            html = r.text[:500_000]
            headers = "\n".join(f"{k}: {v}" for k, v in r.headers.items())
            result["technologies"] = detect(html, headers)
            
    except Exception as e:
        result["error"] =   type(e).__name__

    return result