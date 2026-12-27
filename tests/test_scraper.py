"""Run the whole scraper with a real browser against the local servers."""

import contextlib
import csv
import io
import os
import tempfile
import unittest
from unittest import mock

import config
import main
from tests import local_servers


class ScraperTests(unittest.TestCase):
    def setUp(self):
        self.server, self.site = local_servers.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.output = os.path.join(folder.name, "venues.csv")
        for name, value in (("GROQ_BASE_URL", self.site), ("DELAY_BETWEEN_PAGES", 0),
                            ("RETRY_DELAY_SECONDS", 0.01)):
            patch = mock.patch.object(config, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def run_scraper(self, *args, key="good-key"):
        log = io.StringIO()
        with mock.patch.dict(os.environ, {"GROQ_API_KEY": key}), contextlib.redirect_stdout(log):
            code = main.main([*args, "--output", self.output])
        rows = []
        if os.path.exists(self.output):
            with open(self.output, encoding="utf-8-sig", newline="") as file:
                rows = list(csv.DictReader(file))
        return code, rows, log.getvalue()

    def test_reads_every_page_and_drops_the_invented_venue(self):
        code, rows, log = self.run_scraper("--url", f"{self.site}/venues", "--pages", "5")
        self.assertEqual(code, 0, log)
        self.assertEqual([(r["name"], r["hall"]) for r in rows], [
            ("Lotus Banquets", "Pearl"), ("Lotus Banquets", "Ruby"),
            ("Café Marigold", ""), ("Harbour House", "")])
        self.assertEqual(rows[0]["reviews"], "1204")
        self.assertEqual(rows[2]["price"], "₹1,400 per plate")
        self.assertIn("Left out 'Venue Name 1': not on the page", log)
        self.assertIn("status 404", log)
        self.assertEqual(self.server.requests[0]["model"], config.GROQ_MODEL)

    def test_path_style_pages(self):
        _, rows, log = self.run_scraper(
            "--url", f"{self.site}/venues", "--pages", "2", "--page-style", "path")
        self.assertEqual(len(rows), 4, log)

    def test_stops_when_a_site_repeats_the_same_page(self):
        code, rows, log = self.run_scraper("--url", f"{self.site}/stuck", "--pages", "9")
        self.assertEqual((code, len(rows)), (0, 3), log)
        self.assertEqual(len(self.server.requests), 2)

    def test_respects_robots_txt(self):
        code, rows, log = self.run_scraper("--url", f"{self.site}/private/venues")
        self.assertEqual((code, rows), (1, []))
        self.assertIn("robots.txt", log)
        self.assertEqual(self.server.requests, [])

    def test_wrong_key_is_reported(self):
        code, rows, log = self.run_scraper("--url", f"{self.site}/venues", key="bad")
        self.assertEqual((code, rows), (1, []))
        self.assertIn("Invalid API Key", log)

    def test_waits_and_retries_when_groq_is_busy(self):
        self.server.refuse_next = 2
        code, rows, log = self.run_scraper("--url", f"{self.site}/venues")
        self.assertEqual((code, len(rows)), (0, 3), log)
        self.assertGreaterEqual(len(self.server.requests), 3)

    def test_missing_key(self):
        code, _, log = self.run_scraper(key="")
        self.assertEqual(code, 1)
        self.assertIn(".env.example", log)


if __name__ == "__main__":
    unittest.main()
