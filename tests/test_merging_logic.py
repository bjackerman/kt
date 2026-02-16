import unittest
from unittest.mock import MagicMock
import sys
import os

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# We will need to import the merge function. 
# Since it doesn't exist yet, we'll try to import it and fail, or import the module and access it.
# Ideally, we refactor the code to expose this function. 
# For TDD, I'll assume the function will be named `merge_episodes` in `kill_tony_toolkit`.

from kill_tony_toolkit import merge_episodes

class TestMergingLogic(unittest.TestCase):
    def test_merge_prioritizes_primary_source(self):
        primary = [
            {'episode_number': 100, 'title': 'High Quality Title', 'source': 'primary'}
        ]
        secondary = [
            {'episode_number': 100, 'title': 'Low Quality Title', 'source': 'secondary'},
            {'episode_number': 101, 'title': 'Unique Episode', 'source': 'secondary'}
        ]
        
        merged = merge_episodes(primary, secondary)
        
        self.assertEqual(len(merged), 2)
        
        # Verify Ep 100 is from primary
        ep100 = next(e for e in merged if e['episode_number'] == 100)
        self.assertEqual(ep100['title'], 'High Quality Title')
        
        # Verify Ep 101 is present
        ep101 = next(e for e in merged if e['episode_number'] == 101)
        self.assertEqual(ep101['title'], 'Unique Episode')

    def test_deduplication_within_primary(self):
        # Even if primary has duplicates, we should handle them gracefully (or assume primary is unique? 
        # The task says "deduplication and merging". Let's handle duplicates.)
        primary = [
            {'episode_number': 200, 'title': 'Ep 200 A'},
            {'episode_number': 200, 'title': 'Ep 200 B'} # Duplicate
        ]
        
        merged = merge_episodes(primary, [])
        
        # Depending on policy, maybe we keep the first or last. Let's keep first for stability.
        self.assertEqual(len(merged), 1)
        self.assertEqual(merged[0]['title'], 'Ep 200 A')

if __name__ == '__main__':
    unittest.main()
