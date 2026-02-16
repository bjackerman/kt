import unittest
import os
import pandas as pd

class TestCSVIntegrity(unittest.TestCase):
    def test_scraped_csv_structure(self):
        filename = 'scraped_episodes.csv'
        
        # This test requires the file to exist (run after scrape)
        if not os.path.exists(filename):
            self.skipTest(f"{filename} does not exist yet. Run the scraper first.")
            
        df = pd.read_csv(filename)
        
        # Verify required columns
        expected_cols = ['episode_number', 'title', 'release_date', 'guests', 'regulars', 'youtube_url', 'description']
        for col in expected_cols:
            self.assertIn(col, df.columns, f"Missing column: {col}")
            
        # Verify critical fields are not all null
        self.assertTrue(df['episode_number'].notnull().any(), "Episode numbers should not be all empty")
        self.assertTrue(df['title'].notnull().any(), "Titles should not be all empty")
        
        # Verify data types (roughly)
        self.assertTrue(pd.api.types.is_numeric_dtype(df['episode_number']), "episode_number should be numeric")

if __name__ == '__main__':
    unittest.main()
