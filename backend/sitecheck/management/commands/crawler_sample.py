import time
from django.core.management.base import BaseCommand
from sitecheck.crawler import check_site
from sitecheck.models import SiteVisit


class Command(BaseCommand):
    def add_arguments(self, parser):
        parser.add_argument("path")

    def handle(self, *args, **opts):
        with open(opts["path"]) as f:
            domains = [line.strip().lower() for line in f if line.strip()]

        done = set(SiteVisit.objects.values_list("domain", flat=True))
        todo = [d for d in domains if d not in done]
        self.stdout.write(f"{len(todo)} to crawl ({len(done)} already done)")

        for i, domain in enumerate(todo, 1):
            r = check_site(domain)
            SiteVisit.objects.create(**r)
            self.stdout.write(f"[{i}/{len(todo)}] {domain}: {r['error'] or r['technologies']}")
            time.sleep(1)