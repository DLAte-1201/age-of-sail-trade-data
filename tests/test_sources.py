import unittest
from urllib.error import HTTPError
from unittest.mock import MagicMock, patch
from urllib.parse import unquote

from tests.live_sources import check, citations, probe
from tests.test_tables import read_json
from test_routes import run_routes


class SourceTests(unittest.TestCase):
    def test_close_http_error_bodies(self):
        self.addCleanup(check.cache_clear)
        body = MagicMock()
        url = "https://example.org/busy"
        with patch("tests.live_sources.urlopen", side_effect=HTTPError(url, 429, "Busy", {}, body)):
            self.assertIn("429", probe(url))
            body.close.assert_called_once()

    def test_supplements_are_explicit_and_preserve_page_numbers(self):
        links = citations()
        supplements = read_json("source_access.json")
        self.assertTrue({"S7B4061F", "S4AA4C8E", "SEFF3EBD", "S0795372"} <= supplements.keys())
        for key, item in supplements.items():
            with self.subTest(key=key):
                self.assertIn(key, links)
                self.assertEqual(links[key], item["original"])
                self.assertTrue(item["url"].startswith("https://"))
                self.assertTrue(item["note"])
                if item["kind"] == "archive":
                    self.assertTrue(item["url"].startswith("https://web.archive.org/web/"))
                    self.assertTrue(unquote(item["url"]).endswith(unquote(links[key])))
                else:
                    self.assertEqual(item["kind"], "independent")
                    self.assertEqual(key, "SEFF3EBD")

    def test_query_includes_the_museum_and_its_archive(self):
        for args in [("porcelain",), ("--pacific", "--from", "Manila", "--to", "Acapulco", "--year", "1700")]:
            out = run_routes(*args).stdout
            self.assertIn("S4AA4C8E", out)
            self.assertIn("https://www.metmuseum.org/essays/", out)
            self.assertIn("https://web.archive.org/web/20260719041003/", out)

    def test_network_check_rejects_bad_responses_and_deduplicates_pages(self):
        url = "https://example.org/book.pdf"
        self.addCleanup(check.cache_clear)
        with patch("tests.live_sources.urlopen") as get:
            response = MagicMock(status=200, url=url)
            get.return_value.__enter__.return_value = response
            response.read.return_value = b"%PDF-1.5"
            self.assertIsNone(probe(url + "#page=2"))
            self.assertIsNone(probe(url + "#page=3"))
            self.assertEqual(get.call_count, 1)
            self.assertEqual(get.call_args.args[0].full_url, url)
            for content in (b"", b"<html>missing</html>"):
                check.cache_clear()
                response.read.return_value = content
                self.assertIsNotNone(probe(url))
            response.read.return_value = b"<title>Just a moment...</title>"
            self.assertIsNotNone(probe("https://example.org/challenge"))
            get.side_effect = TimeoutError("timed out")
            self.assertIn("timed out", probe("https://example.org/slow"))
            self.assertIsNotNone(probe("http://example.org/"))
