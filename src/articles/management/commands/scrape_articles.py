from django.core.management.base import BaseCommand
from articles.scraper import scrape_article
from articles.models import Article
from django.utils import timezone
import pytz

URLS = [
    "https://galicjaexpress.pl/ford-c-max-jaki-silnik-benzynowy-wybrac-aby-zaoszczedzic-na-paliwie",
    "https://galicjaexpress.pl/bmw-e9-30-cs-szczegolowe-informacje-o-osiagach-i-historii-modelu",
    "https://take-group.github.io/example-blog-without-ssr/jak-kroic-piers-z-kurczaka-aby-uniknac-suchych-kawalkow-miesa",
    "https://take-group.github.io/example-blog-without-ssr/co-mozna-zrobic-ze-schabu-oprocz-kotletow-5-zaskakujacych-przepisow",
]


class Command(BaseCommand):
    help = "Scrape predefined articles and save them to the database"

    def handle(self, *args, **options):
        total = len(URLS)
        for idx, url in enumerate(URLS, start=1):
            self.stdout.write(f"Scraping article {idx}/{total}: {url}")

            # skip if exists
            if Article.objects.filter(source_url=url).exists():
                self.stdout.write(self.style.NOTICE(f"Exists, skipping: {url}"))
                continue

            try:
                data = scrape_article(url)
            except Exception as e:
                self.stderr.write(f"Failed to fetch {url}: {e}")
                continue

            published_at = data.get("published_at")
            if not published_at:
                # If no date found, set default date with 00:00:00 in site's timezone
                # Use current date as fallback but set time to 00:00:00
                now = timezone.now().astimezone(pytz.UTC)
                published_at = now.replace(hour=0, minute=0, second=0, microsecond=0)

            # create Article
            try:
                Article.objects.create(
                    source_url=data["source_url"],
                    source_domain=data["source_domain"],
                    title=data["title"] or "",
                    html_content=data["html_content"] or "",
                    text_content=data["text_content"] or "",
                    published_at=published_at,
                )
                self.stdout.write(self.style.SUCCESS(f"Saved: {url}"))
            except Exception as e:
                self.stderr.write(f"Failed to save {url}: {e}")
