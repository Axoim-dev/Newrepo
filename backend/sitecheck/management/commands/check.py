import re, time
import httpx
from django.core.management.base import BaseCommand
from sitecheck.models import SiteVisit

UA = "AUTechSurveyBot/0.1 (research sample; contact: cocomelom.jj13@gmail.com)"

# platform -> regexes where ANY one counts as definitive evidence
MARKERS = {
    "WordPress": [r"/wp-json/", r"/wp-content/", r'name=["\']generator["\'][^>]*WordPress', r"/wp-includes/"],
    "WooCommerce": [r"woocommerce", r"wc-ajax"],
    "Shopify": [r"cdn\.shopify\.com", r"Shopify\.theme", r"shopify-section"],
    "Wix": [r"wixstatic\.com", r"static\.parastorage\.com", r"X-Wix-"],
    "Squarespace": [r"squarespace\.com", r"Static\.SQUARESPACE_CONTEXT", r"sqs-"],
    "Weebly": [r"weebly\.com", r"editmysite\.com"],
    "BigCommerce": [r"bigcommerce\.com", r"cdn11\.bigcommerce"],
    "Joomla": [r'content=["\']Joomla', r"/media/jui/", r"/media/system/js/"],
}


def has_marker(platform, html, header_text):
    blob = html + "\n" + header_text
    return any(re.search(p, blob, re.I) for p in MARKERS[platform])


class Command(BaseCommand):
    def handle(self, *args, **opts):
        flagged, checked, ok = [], 0, 0
        qs = SiteVisit.objects.filter(http_status=200)
        with httpx.Client(headers={"User-Agent": UA}, timeout=10, follow_redirects=True) as c:
            for v in qs:
                plats = [t for t in v.technologies if t in MARKERS]
                if not plats:
                    continue
                try:
                    r = c.get(f"https://{v.domain}/")
                    html = r.text[:500_000]
                    hdr = "\n".join(f"{k}: {x}" for k, x in r.headers.items())
                    print(v.domain, r.status_code, len(html))
                except Exception as e:
                    print(f"{v.domain}: refetch failed ({type(e).__name__})")
                    continue
                for p in plats:
                    checked += 1
                    if has_marker(p, html, hdr):
                        ok += 1
                    else:
                        flagged.append((v.domain, p))
                        print(f"FLAG  {v.domain}  labelled {p}, no definitive marker")
                time.sleep(1)
        print(f"\n{ok}/{checked} platform labels backed by a definitive marker")
        print(f"{len(flagged)} flagged for manual review")