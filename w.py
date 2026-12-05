"""Pull a random sample of .au domains from Common Crawl's public index.
Usage: py get_domains.py 300 domains.txt
Needs: pip install httpx
"""
import json, random, sys, time
from urllib.parse import urlparse
import httpx

UA = "AUTechSurveyBot/0.1 (research sample; contact: YOUR_EMAIL_HERE)"
SECOND_LEVEL = {"com", "net", "org", "edu", "gov", "asn", "id"}   # com.au, net.au, ...


def registrable(host: str):
    """sub.shop.example.com.au -> example.com.au ; example.au -> example.au"""
    parts = host.lower().strip(".").split(".")
    if len(parts) < 2 or parts[-1] != "au":
        return None
    if parts[-2] in SECOND_LEVEL:
        return ".".join(parts[-3:]) if len(parts) >= 3 else None
    return ".".join(parts[-2:])


def main(target: int, out_path: str):
    out_path = "backend/"+out_path
    with httpx.Client(headers={"User-Agent": UA}, timeout=120) as c:
        crawl = c.get("https://index.commoncrawl.org/collinfo.json").json()[0]["id"]   # latest crawl
        base = f"https://index.commoncrawl.org/{crawl}-index"
        q = {"url": "*.com.au", "output": "json", "fl": "url", "filter": "=status:200"}
        pages = int(c.get(base, params={**q, "showNumPages": "true"}).json()["pages"])
        print(f"crawl {crawl}: {pages} index pages")

        domains = set()
        for p in random.sample(range(pages), min(pages, 40)):     # random pages avoid an A-only list
            r = c.get(base, params={**q, "page": p})
            for line in r.text.splitlines():
                try:
                    host = urlparse(json.loads(line)["url"]).hostname
                except Exception:
                    continue
                d = registrable(host) if host else None
                if d:
                    domains.add(d)
            print(f"page {p}: {len(domains)} domains so far")
            if len(domains) >= target * 3:       # collect extra, then sample
                break
            time.sleep(2)                         # be polite to their server

    chosen = random.sample(sorted(domains), min(target, len(domains)))
    with open(out_path, "w") as f:
        f.write("\n".join(chosen) + "\n")
    print(f"wrote {len(chosen)} domains to {out_path}")


if __name__ == "__main__":
    main(int(sys.argv[1]), sys.argv[2])