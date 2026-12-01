"""
Unit tests for BrowserResult model (Part 21).
"""

import unittest
from browser.browser_result import BrowserResult


class TestBrowserResult(unittest.TestCase):
    """
    Test suite for BrowserResult creation and serialization.
    """

    def test_1_default_browser_result(self):
        res = BrowserResult()
        self.assertFalse(res.success)
        self.assertEqual(res.action, "OPEN")
        self.assertEqual(res.browser_name, "")
        self.assertFalse(res.executed)

    def test_2_to_dict_serialization(self):
        res = BrowserResult(
            success=True,
            action="SEARCH",
            browser_name="Chrome",
            url="https://www.google.com/search?q=java",
            query="java",
            message="Search complete",
            executed=True,
        )
        d = res.to_dict()
        self.assertTrue(d["success"])
        self.assertEqual(d["action"], "SEARCH")
        self.assertEqual(d["browser_name"], "Chrome")
        self.assertEqual(d["query"], "java")
        self.assertTrue(d["executed"])


if __name__ == "__main__":
    unittest.main()
