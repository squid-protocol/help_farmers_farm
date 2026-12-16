import html
import re

from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from helpfarmersfarm.seo import PUBLIC_PAGES

SITE = "https://helpingfarmersfarm.com"


@override_settings(SITE_URL=SITE, ALLOWED_HOSTS=["testserver", "www.helpingfarmersfarm.com"])
class SeoTagsTests(TestCase):
    def setUp(self):
        cache.clear()

    def _meta(self, body, attr, name):
        match = re.search(rf'<meta {attr}="{re.escape(name)}" content="([^"]*)">', body)
        self.assertIsNotNone(match, f"missing {attr}={name}")
        return html.unescape(match.group(1))

    def test_public_pages_have_title_description_and_canonical(self):
        titles = set()
        for name in PUBLIC_PAGES:
            with self.subTest(page=name):
                url = reverse(name)
                body = self.client.get(url).content.decode()
                title = html.unescape(re.search(r"<title>(.*?)</title>", body).group(1))
                description = self._meta(body, "name", "description")
                self.assertLess(len(title), 60)
                self.assertGreaterEqual(len(description), 120)
                self.assertLessEqual(len(description), 155)
                self.assertIn(f'<link rel="canonical" href="{SITE}{url}">', body)
                self.assertEqual(self._meta(body, "property", "og:url"), f"{SITE}{url}")
                self.assertEqual(self._meta(body, "property", "og:title"), title)
                titles.add(title)
        self.assertEqual(len(titles), len(PUBLIC_PAGES), "each public page needs its own title")

    def test_canonical_ignores_request_host_and_query(self):
        body = self.client.get("/faq/?utm_source=x", HTTP_HOST="www.helpingfarmersfarm.com").content.decode()
        self.assertIn(f'<link rel="canonical" href="{SITE}/faq/">', body)

    def test_homepage_has_json_ld(self):
        body = self.client.get("/").content.decode()
        self.assertIn('<script type="application/ld+json">', body)
        self.assertIn('"@type": "WebSite"', body)


@override_settings(SITE_URL=SITE, ALLOWED_HOSTS=["testserver", "www.helpingfarmersfarm.com"])
class SitemapRobotsTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_sitemap_lists_public_pages_on_canonical_host(self):
        response = self.client.get("/sitemap.xml", HTTP_HOST="www.helpingfarmersfarm.com")
        self.assertEqual(response.status_code, 200)
        body = response.content.decode()
        for name in PUBLIC_PAGES:
            self.assertIn(f"<loc>{SITE}{reverse(name)}</loc>", body)
        self.assertNotIn("www.helpingfarmersfarm.com", body)
        self.assertNotIn("/accounts/", body)

    def test_robots_points_to_sitemap_and_blocks_app_areas(self):
        response = self.client.get("/robots.txt")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/plain")
        body = response.content.decode()
        self.assertIn(f"Sitemap: {SITE}/sitemap.xml", body)
        for prefix in ("/admin/", "/accounts/", "/farm/", "/log-hours/", "/analytics/", "/billing/"):
            self.assertIn(f"Disallow: {prefix}", body)
        self.assertNotIn("Disallow: /\n", body)
