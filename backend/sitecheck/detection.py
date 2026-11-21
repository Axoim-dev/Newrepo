import re

RULES = [
    ("WordPress", "html", r"wp-content/|wp-includes/"),
    ("WooCommerce", "html", r"woocommerce"),
    ("Shopify", "html", r"cdn\.shopify\.com"),
    ("Cloudflare", "headers", r"server: cloudflare"),
]

def detect(html, headers):
    found = []

    for name, where, pattern in RULES:
        text = html if where == "html" else headers

        if re.search(pattern, text, re.I):
            found.append(name)
    return found