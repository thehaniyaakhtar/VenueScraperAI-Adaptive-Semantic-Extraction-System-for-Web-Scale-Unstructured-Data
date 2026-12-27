import csv
import os
import tempfile
import unittest

from models.venue import Venue
from utils.data_utils import VenueStore, parse_venues
from utils.scraper_utils import page_url

REQUIRED = ["name", "location"]


class ParseTests(unittest.TestCase):
    def test_invented_and_incomplete_venues_are_left_out(self):
        items = [
            {"name": "Lotus Banquets", "location": "Andheri"},
            {"name": "Venue Name 1", "location": "Location 1"},
            {"name": "Lotus Banquets", "location": None},
            {"location": "Andheri"},
        ]
        venues, rejected = parse_venues(items, "**Lotus  Banquets** Andheri", REQUIRED)
        self.assertEqual([v.name for v in venues], ["Lotus Banquets"])
        self.assertEqual([r for _, r in rejected],
                         ["not on the page", "no location", "wrong format"])

    def test_part_of_a_word_does_not_count_as_a_match(self):
        venues, _ = parse_venues([{"name": "Inn", "location": "X"}], "Dinner menu", REQUIRED)
        self.assertEqual(venues, [])

    def test_untidy_values(self):
        venue = Venue(name=" Lotus \n Hall ", price=850, rating="n/a", reviews="1,204")
        self.assertEqual((venue.name, venue.price, venue.rating, venue.reviews),
                         ("Lotus Hall", "850", None, 1204))
        self.assertIsNone(Venue(name="A", rating=47).rating)


class StoreTests(unittest.TestCase):
    def test_duplicates_fill_gaps_and_halls_stay_separate(self):
        store = VenueStore()
        self.assertEqual(store.add([Venue(name="Lotus", hall="Pearl", location="Andheri")]), 1)
        self.assertEqual(store.add([
            Venue(name="LOTUS", hall="Pearl", location="Andheri", price="Rs. 850"),
            Venue(name="Lotus", hall="Ruby", location="Andheri"),
        ]), 1)
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "out.csv")
            store.save(path)
            with open(path, encoding="utf-8-sig", newline="") as file:
                rows = list(csv.DictReader(file))
        self.assertEqual([(r["name"], r["hall"], r["price"]) for r in rows],
                         [("Lotus", "Pearl", "Rs. 850"), ("Lotus", "Ruby", "")])


class PageUrlTests(unittest.TestCase):
    def test_styles(self):
        self.assertEqual(page_url("https://a.in/x", 1, "path"), "https://a.in/x")
        self.assertEqual(page_url("https://a.in/x/", 2, "path"), "https://a.in/x/page/2/")
        self.assertEqual(page_url("https://a.in/x", 2, "query"), "https://a.in/x?page=2")
        self.assertEqual(page_url("https://a.in/x?a=1", 2, "query"), "https://a.in/x?a=1&page=2")


if __name__ == "__main__":
    unittest.main()
