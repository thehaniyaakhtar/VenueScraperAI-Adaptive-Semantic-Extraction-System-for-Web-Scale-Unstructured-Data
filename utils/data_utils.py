"""Check, combine and save venues. Nothing here uses the network."""

import csv
import re

from pydantic import ValidationError

from models.venue import Venue

FIELDS = list(Venue.model_fields)


def normalise(text: str) -> str:
    return " ".join(re.findall(r"\w+", text.lower()))


def parse_venues(items: list[dict], page_text: str, required: list[str]):
    """Return (venues, rejected).

    A language model can fill gaps with believable venues that don't exist, so a
    venue is kept only if its name appears in the text of the page.
    """
    page = f" {normalise(page_text)} "
    venues, rejected = [], []
    for item in items:
        try:
            venue = Venue.model_validate(item)
        except ValidationError:
            rejected.append((str(item.get("name") or "?"), "wrong format"))
            continue
        missing = [key for key in required if not getattr(venue, key)]
        name = normalise(venue.name)
        if missing:
            rejected.append((venue.name or "?", f"no {', '.join(missing)}"))
        elif not name or f" {name} " not in page:
            rejected.append((venue.name, "not on the page"))
        else:
            venues.append(venue)
    return venues, rejected


class VenueStore:
    """Venues found so far, without duplicates."""

    def __init__(self):
        self._venues: dict[tuple, Venue] = {}

    def __len__(self):
        return len(self._venues)

    def add(self, venues: list[Venue]) -> int:
        """Add venues and return how many were new.

        Page pieces overlap, so a venue can arrive twice with different fields
        missing. The second copy fills the gaps in the first.
        """
        new = 0
        for venue in venues:
            key = tuple(normalise(v) for v in (venue.name, venue.hall, venue.location))
            known = self._venues.get(key)
            if known is None:
                self._venues[key] = venue
                new += 1
                continue
            for field in FIELDS:
                if getattr(known, field) in ("", None):
                    setattr(known, field, getattr(venue, field))
        return new

    def save(self, path: str) -> None:
        # utf-8-sig makes Excel show the rupee sign correctly.
        with open(path, "w", newline="", encoding="utf-8-sig") as file:
            writer = csv.DictWriter(file, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(v.model_dump() for v in self._venues.values())
