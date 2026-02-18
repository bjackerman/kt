import unittest

from ratetony_scraper import (
    parse_robots_disallow,
    parse_sitemap,
    classify_url,
    parse_episode_url,
    parse_episode_page,
    scrape_ratetony_episodes,
)


SAMPLE_SITEMAP = """<?xml version=\"1.0\" encoding=\"UTF-8\"?>
<urlset xmlns=\"http://www.sitemaps.org/schemas/sitemap/0.9\">
  <url>
    <loc>https://www.ratetony.com/episode/abc123/kt-755-test/</loc>
    <lastmod>2026-02-12T08:49:23.567Z</lastmod>
  </url>
  <url>
    <loc>https://www.ratetony.com/member/guests/xyz789/sal-vulcano/</loc>
    <lastmod>2026-02-12T08:49:23.567Z</lastmod>
  </url>
</urlset>"""

SAMPLE_EPISODE_HTML = """
<html>
<head>
<title>KT #755 | Rate Tony</title>
<meta name=\"description\" content=\"Episode metadata page\" />
<meta property=\"og:title\" content=\"KT #755\" />
<script type=\"application/ld+json\">{
  \"@context\":\"https://schema.org\",
  \"@type\":\"PodcastEpisode\",
  \"name\":\"KT #755\",
  \"description\":\"What a stacked panel\",
  \"partOfSeries\":{\"url\":\"https://www.youtube.com/user/Redban\"}
}</script>
</head>
<body></body>
</html>
"""


class TestRateTonyScraper(unittest.TestCase):
    def test_robots_disallow(self):
        robots = """User-agent: *\nDisallow: /authenticate\nDisallow: /account\n"""
        rules = parse_robots_disallow(robots)
        self.assertEqual(rules, ['/authenticate', '/account'])

    def test_sitemap_parse_and_classify(self):
        entries = parse_sitemap(SAMPLE_SITEMAP)
        self.assertEqual(len(entries), 2)
        self.assertEqual(classify_url(entries[0].loc), 'episode')
        self.assertEqual(classify_url(entries[1].loc), 'other')

    def test_url_parser(self):
        ep = parse_episode_url('https://www.ratetony.com/episode/abc123/kt-755-test/')
        self.assertEqual(ep['ratetony_episode_id'], 'abc123')

    def test_episode_page_parse(self):
        episode = parse_episode_page(
            SAMPLE_EPISODE_HTML,
            'https://www.ratetony.com/episode/abc123/kt-755-test/',
            sitemap_lastmod='2026-02-12T08:49:23.567Z',
        )
        self.assertEqual(episode['ratetony_episode_id'], 'abc123')
        self.assertEqual(episode['episode_number'], 755)
        self.assertEqual(episode['title'], 'KT #755')

    def test_end_to_end_with_fake_fetcher(self):
        robots = "User-agent: *\nDisallow: /authenticate\nDisallow: /account\n"
        payloads = {
            'https://www.ratetony.com/robots.txt': robots,
            'https://www.ratetony.com/sitemap.xml': SAMPLE_SITEMAP,
            'https://www.ratetony.com/episode/abc123/kt-755-test/': SAMPLE_EPISODE_HTML,
        }

        def fake_fetch(url):
            return payloads[url]

        episodes = scrape_ratetony_episodes(fetcher=fake_fetch, sleep_seconds=0)
        self.assertEqual(len(episodes), 1)


if __name__ == '__main__':
    unittest.main()
