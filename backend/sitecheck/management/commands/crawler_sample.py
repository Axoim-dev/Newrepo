import time
from django.core.management.base import BaseCommand
from sitecheck.crawler import check_site
from sitecheck.models import SiteVisit

class Command(BaseCommand):
    def add_arguments(self, parser):
        parser.add_argument("path")

    def handle(self, *args, **opts):
        SiteVisit.objects.all().delete()
        for line in open(opts["path"]).readlines()[:20]:
            line = line.replace("\n", "")
            domain = line.strip().lower()
            if not domain:
                continue
            r = check_site(domain)
            SiteVisit.objects.create(**r)
            self.stdout.write(f"{domain}: {r['error'] or r['technologies']}")
            time.sleep(1)