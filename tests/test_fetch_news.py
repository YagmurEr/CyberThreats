import unittest
from io import BytesIO
from unittest.mock import patch
from zoneinfo import ZoneInfo

from scripts import fetch_news


class NewsFeedTest(unittest.TestCase):
    def test_source_timezone_parses_local_rss_dates(self):
        local = ZoneInfo("Europe/Brussels")
        self.assertEqual(fetch_news.tarih_coz("Wed, 09 Dec 2026 00:10:00 CET", local).isoformat(),
                         "2026-12-08T23:10:00+00:00")

    def test_microsoft_filters_unrelated_titles_before_retention(self):
        source = next(s for s in fetch_news.KAYNAK["kaynaklar"]
                      if s["ad"] == "Microsoft Security Update Guide")
        feed = b"""<rss><channel>
        <item><title>Active Directory Security Update</title><link>https://example.org/ad</link>
        <pubDate>Wed, 09 Dec 2026 12:00:00 GMT</pubDate></item>
        <item><title>Windows Storage Update</title><link>https://example.org/storage</link>
        <pubDate>Wed, 09 Dec 2026 12:00:00 GMT</pubDate></item>
        </channel></rss>"""
        with patch.object(fetch_news.urllib.request, "urlopen", return_value=BytesIO(feed)):
            news = fetch_news.akis_oku(source)
        self.assertEqual([h["baslik"] for h in news], ["Active Directory Security Update"])
