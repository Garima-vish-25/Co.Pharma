import os
import sys
import unittest
from unittest.mock import Mock, patch

import requests


class TwitterCrawlerTest(unittest.TestCase):
    def crawl(self, status, body, max_requests=1):
        response = requests.Response()
        response.status_code = status
        response._content = body
        db = Mock()
        modules = {"database": db, "core.pii_vault": Mock(), "langchain_ollama": None}
        with patch.dict(sys.modules, modules), patch.dict(os.environ, {
            "TWITTERAPI_IO_KEY": "offline", "TWITTER_SAFE_MAX_REQUESTS": "3",
            "TWITTER_SAFE_MAX_TWEETS": "10",
        }), patch("requests.get", return_value=response) as get:
            from crawler import run_twitterapi_crawler

            self.addCleanup(get.assert_called_once)
            self.addCleanup(db.save_intake.assert_not_called)
            return run_twitterapi_crawler("example", max_requests=max_requests)

    def test_retired_search_fails_instead_of_reporting_zero_results(self):
        with self.assertRaisesRegex(RuntimeError, "TwitterAPI.io.*410"):
            self.crawl(410, b'{"status":"error","code":"service_discontinued"}', max_requests=3)

    def test_empty_search_is_still_successful(self):
        result = self.crawl(200, b'{"tweets":[]}')
        self.assertEqual(result["total_saved"], 0)
        self.assertEqual(result["api_requests_used"], 1)
