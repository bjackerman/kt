import unittest
import os
import csv


class TestCSVIntegrity(unittest.TestCase):
    def test_scraped_csv_structure(self):
        filename = 'scraped_episodes.csv'

        # This test requires the file to exist (run after scrape)
        if not os.path.exists(filename):
            self.skipTest(f"{filename} does not exist yet. Run the scraper first.")

        with open(filename, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            columns = reader.fieldnames or []

        expected_cols = ['episode_number', 'title', 'release_date', 'guests', 'regulars', 'youtube_url', 'description']
        for col in expected_cols:
            self.assertIn(col, columns, f"Missing column: {col}")

        self.assertTrue(any(row.get('episode_number') for row in rows), "Episode numbers should not be all empty")
        self.assertTrue(any(row.get('title') for row in rows), "Titles should not be all empty")

        # Verify episode_number is numeric for non-empty values
        for row in rows:
            value = (row.get('episode_number') or '').strip()
            if value:
                self.assertTrue(value.isdigit(), f"episode_number should be numeric, got {value}")


if __name__ == '__main__':
    unittest.main()
