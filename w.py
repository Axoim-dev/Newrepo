"""Usage: py get_domains.py 1500 domains.txt"""
import json, random, sys, time
from urllib.parse import urlparse
import httpx

UA = "AUTechSurveyBot/0.1 (research sample; contact: YOUR_EMAIL_HERE)"
SECOND_LEVEL = {"com", "net", "org", "edu", "gov", "asn", "id"}
PER_PAGE = 10        # domains kept per index page
MAX_PAGES = 300


def registrable(host: str):
    parts = host.lower().strip(".").split(".")
    if len(parts) < 2 or parts[-1] != "au":
        return None
    if parts[-2] in SECOND_LEVEL:
        return ".".join(parts[-3:]) if len(parts) >= 3 else None
    return ".".join(parts[-2:])


def get(c, url, params, tries=3):
    for i in range(tries):
        try:
            r = c.get(url, params=params)
            if r.status_code == 200:
                return r
        except httpx.HTTPError:
            pass
        time.sleep(5 * (i + 1))
    return None


def main(target: int, out_path: str):
    out_path = "backend/" + out_path
    with httpx.Client(headers={"User-Agent": UA}, timeout=120) as c:
        crawl = c.get("https://index.commoncrawl.org/collinfo.json").json()[0]["id"]
        base = f"https://index.commoncrawl.org/{crawl}-index"
        q = {"url": "*.com.au", "output": "json", "fl": "url", "filter": "=status:200"}
        pages = int(get(c, base, {**q, "showNumPages": "true"}).json()["pages"])
        print(f"crawl {crawl}: {pages} index pages")

        domains = set()
        for n, p in enumerate(random.sample(range(pages), min(pages, MAX_PAGES)), 1):
            r = get(c, base, {**q, "page": p})
            if r is None:
                print(f"page {p}: failed, skipping")
                continue
            found = set()
            for line in r.text.splitlines():
                try:
                    host = urlparse(json.loads(line)["url"]).hostname
                except Exception:
                    continue
                d = registrable(host) if host else None
                if d:
                    found.add(d)
            domains |= set(random.sample(sorted(found), min(PER_PAGE, len(found))))
            print(f"[{n}] page {p}: {len(domains)} domains")
            if len(domains) >= target:
                break
            time.sleep(2)

    chosen = random.sample(sorted(domains), min(target, len(domains)))
    with open(out_path, "w") as f:
        f.write("\n".join(chosen) + "\n")
    print(f"wrote {len(chosen)} domains to {out_path}")


if __name__ == "__main__":
    main(int(sys.argv[1]), sys.argv[2])