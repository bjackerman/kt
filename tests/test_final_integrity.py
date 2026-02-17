import unittest
import sqlite3
import os

class TestFinalIntegrity(unittest.TestCase):
    def setUp(self):
        self.db_file = 'kill_tony.db'
        if not os.path.exists(self.db_file):
            self.skipTest("Database does not exist.")
        self.conn = sqlite3.connect(self.db_file)
        self.cursor = self.conn.cursor()

    def tearDown(self):
        self.conn.close()

    def test_episode_count(self):
        # We expect at least 747 from scrape + manual entries.
        self.cursor.execute("SELECT COUNT(*) FROM Episodes")
        count = self.cursor.fetchone()[0]
        self.assertGreaterEqual(count, 747, f"Total episode count should be at least 747, found {count}")

    def test_episode_sequence(self):
        # Check for gaps in episode numbers (where possible)
        self.cursor.execute("SELECT episode_number FROM Episodes ORDER BY episode_number")
        episodes = [r[0] for r in self.cursor.fetchall()]
        
        # There might be some gaps in the real history, but we should have a continuous run for the most part.
        # Let's check for any missing numbers between 1 and the maximum.
        max_ep = max(episodes)
        min_ep = min(episodes)
        
        missing = set(range(min_ep, max_ep + 1)) - set(episodes)
        # We allow some missing if they are known gaps, but let's see what they are.
        if missing:
            print(f"Warning: Missing episode numbers: {sorted(list(missing))}")
            # For now, we'll just log it. If the backlog is truly 700+, we shouldn't have hundreds missing.
            self.assertLess(len(missing), 50, f"Too many missing episodes in sequence: {len(missing)}")

if __name__ == '__main__':
    unittest.main()
