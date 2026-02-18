import csv
import os
import sqlite3
import tempfile
import unittest

from kill_tony_toolkit import (
    connect_db,
    load_locations,
    load_venues,
    load_people,
    load_ratetony_episodes,
)


class TestRateTonyDbLoad(unittest.TestCase):
    def test_load_ratetony_episode_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = os.path.join(tmp, 'test.db')
            with sqlite3.connect(db_path) as conn, open('kill_tony_complete.sql', 'r', encoding='utf-8') as f:
                conn.executescript(f.read())

            episodes_csv = os.path.join(tmp, 'ratetony_episodes.csv')
            with open(episodes_csv, 'w', newline='', encoding='utf-8') as f:
                w = csv.DictWriter(f, fieldnames=[
                    'ratetony_episode_id', 'slug', 'canonical_url', 'sitemap_lastmod',
                    'episode_number', 'title', 'description', 'youtube_url', 'scraped_at'
                ])
                w.writeheader()
                w.writerow({
                    'ratetony_episode_id': 'abc123',
                    'slug': 'kt-755-test',
                    'canonical_url': 'https://www.ratetony.com/episode/abc123/kt-755-test/',
                    'sitemap_lastmod': '2026-02-12T08:49:23.567Z',
                    'episode_number': '755',
                    'title': 'KT #755',
                    'description': 'desc',
                    'youtube_url': 'https://www.youtube.com/watch?v=123',
                    'scraped_at': '2026-02-18T00:00:00Z',
                })

            conn = connect_db(db_path)
            load_locations(conn)
            load_venues(conn)
            load_people(conn)
            load_ratetony_episodes(conn, episodes_csv)

            cur = conn.cursor()
            cur.execute('SELECT COUNT(*) FROM RateTonyEpisodeMap')
            self.assertEqual(cur.fetchone()[0], 1)
            conn.close()


if __name__ == '__main__':
    unittest.main()
