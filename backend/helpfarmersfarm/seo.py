"""Search-engine basics: canonical URLs, the sitemap and robots.txt.

Every absolute URL we hand to search engines (canonical links, Open Graph
URLs, sitemap entries, the robots.txt Sitemap line) is built from
settings.SITE_URL, never from the request's Host header. That way the
www. and apex hosts cannot both end up indexed as separate pages.
"""

from urllib.parse import urlsplit

from django.conf import settings
from django.contrib.sitemaps import Sitemap
from django.http import HttpResponse
from django.urls import reverse
from django.views.decorators.cache import cache_page
from django.views.decorators.http import require_GET

# Public, crawlable pages (URL names). Anything behind a login stays out.
PUBLIC_PAGES = ["home", "about", "faq", "pricing", "contact", "privacy", "terms"]

# Private or app-only path prefixes that crawlers should skip.
DISALLOWED_PREFIXES = [
    "/admin/",
    "/accounts/",
    "/analytics/",
    "/billing/",
    "/farm/",
    "/log-hours/",
    "/directory/",
    "/edit/",
    "/delete/",
    "/media/",
]


def site_url():
    return settings.SITE_URL.rstrip("/")


def seo(request):
    """Template context processor: the canonical base URL and this page's canonical URL."""
    return {
        "SITE_URL": site_url(),
        "canonical_url": site_url() + request.path,
    }


class PublicPagesSitemap(Sitemap):
    changefreq = "monthly"

    def items(self):
        return PUBLIC_PAGES

    def location(self, item):
        return reverse(item)

    def priority(self, item):
        return 1.0 if item == "home" else 0.5

    def get_protocol(self, protocol=None):
        return urlsplit(site_url()).scheme

    def get_domain(self, site=None):
        return urlsplit(site_url()).netloc


SITEMAPS = {"pages": PublicPagesSitemap}


@require_GET
@cache_page(60 * 60)
def robots_txt(request):
    lines = ["User-agent: *"]
    lines += [f"Disallow: {prefix}" for prefix in DISALLOWED_PREFIXES]
    lines += ["Allow: /accounts/signup/", "", f"Sitemap: {site_url()}/sitemap.xml", ""]
    return HttpResponse("\n".join(lines), content_type="text/plain")
