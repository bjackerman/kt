import unittest
from unittest.mock import patch, MagicMock
import sys
import os

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from kill_tony_toolkit import scrape_killtonydb

class TestScraperPagination(unittest.TestCase):
    @patch('kill_tony_toolkit.requests.get')
    def test_scrape_handles_pagination(self, mock_get):
        # Mock responses for 2 pages
        # Page 1: Episodes 747-740
        # Page 2: Episodes 739-730
        # Empty response for Page 3 to stop loop
        
        mock_response_p1 = MagicMock()
        mock_response_p1.status_code = 200
        mock_response_p1.json.return_value = {
            'episodes': [{'episodeNumber': i, 'title': f'Ep {i}'} for i in range(747, 740, -1)]
        }
        
        mock_response_p2 = MagicMock()
        mock_response_p2.status_code = 200
        mock_response_p2.json.return_value = {
            'episodes': [{'episodeNumber': i, 'title': f'Ep {i}'} for i in range(739, 730, -1)]
        }
        
        mock_response_p3 = MagicMock()
        mock_response_p3.status_code = 200
        mock_response_p3.json.return_value = {'episodes': []}

        # configure side_effect for consecutive calls
        mock_get.side_effect = [mock_response_p1, mock_response_p2, mock_response_p3]

        episodes = scrape_killtonydb()
        
        # We expect 7 + 9 = 16 episodes total if pagination works
        # Current implementation only makes one call, so it will get 7
        self.assertEqual(len(episodes), 16)
        self.assertEqual(mock_get.call_count, 3)

if __name__ == '__main__':
    unittest.main()
