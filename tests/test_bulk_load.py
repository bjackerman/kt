import unittest
import sqlite3
import os

class TestBulkLoad(unittest.TestCase):
    def test_episode_count_after_load(self):
        db_file = 'kill_tony.db'
        
        if not os.path.exists(db_file):
            self.skipTest("Database does not exist.")
            
        conn = sqlite3.connect(db_file)
        cursor = conn.cursor()
        
        # We expect at least 747 episodes from the scrape
        cursor.execute("SELECT COUNT(*) FROM Episodes")
        count = cursor.fetchone()[0]
        
        # Since the loader is idempotent, we should have at least 747.
        # If it was empty before, it should be exactly 747 (plus any manual ones not in the scrape).
        self.assertGreaterEqual(count, 747, f"Expected at least 747 episodes, found {count}")
        
        conn.close()

if __name__ == '__main__':
    unittest.main()
