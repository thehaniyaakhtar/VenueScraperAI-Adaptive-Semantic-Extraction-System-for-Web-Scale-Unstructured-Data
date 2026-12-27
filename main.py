"""Collect wedding venues from listing pages into a CSV file."""

import argparse
import asyncio
import os
import sys

from crawl4ai import AsyncWebCrawler
from playwright.async_api import Error as BrowserError

import config
from utils.data_utils import VenueStore, parse_venues
from utils.scraper_utils import (
    PageError,
    fetch_page,
    get_browser_config,
    get_llm_strategy,
    get_run_config,
    page_url,
)


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--city", nargs="+", default=[config.DEFAULT_CITY],
                        help="one or more VenueLook cities (default: %(default)s)")
    parser.add_argument("--url", nargs="+", help="listing pages to use instead of --city")
    parser.add_argument("--pages", type=int, default=1, help="most pages to read per listing")
    parser.add_argument("--page-style", choices=["query", "path"], default="query",
                        help="?page=2 or /page/2/")
    parser.add_argument("--output", default="venues.csv")
    parser.add_argument("--show-browser", action="store_true")
    args = parser.parse_args(argv)
    if args.pages < 1:
        parser.error("--pages must be at least 1")
    return args


async def scrape(args, api_key: str) -> tuple[VenueStore, int]:
    """Return the venues found and the number of problems."""
    listings = args.url or [
        config.BASE_URL.format(city=c.strip().lower().replace(" ", "-")) for c in args.city
    ]
    store, problems = VenueStore(), 0
    strategy = get_llm_strategy(api_key)
    run_config = get_run_config(strategy)
    first = True

    async with AsyncWebCrawler(config=get_browser_config(not args.show_browser)) as crawler:
        for listing in listings:
            for number in range(1, args.pages + 1):
                if not first:
                    await asyncio.sleep(config.DELAY_BETWEEN_PAGES)
                first = False

                url = page_url(listing, number, args.page_style)
                print(f"\nReading {url}")
                try:
                    page = await fetch_page(crawler, url, run_config)
                except PageError as error:
                    print(f"  Skipped: {error}")
                    problems += 1
                    break

                venues, rejected = parse_venues(page.items, page.text, config.REQUIRED_KEYS)
                new = store.add(venues)
                # Saved after every page, so stopping early keeps what was found.
                if new:
                    store.save(args.output)
                print(f"  {len(venues)} venues, {new} new")
                for name, reason in rejected:
                    print(f"  Left out '{name}': {reason}")
                for error in page.errors:
                    print(f"  Part of this page could not be read: {error[:200]}")
                problems += len(page.errors)

                if page.errors and not page.items:
                    break
                if not new:
                    print("  Nothing new, so moving on")
                    break

    print(f"\nTokens used: {strategy.total_usage.total_tokens:,}")
    return store, problems


def main(argv=None) -> int:
    args = parse_args(argv)
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        print("GROQ_API_KEY is missing. Copy .env.example to .env and add your key.")
        return 1
    try:
        store, problems = asyncio.run(scrape(args, api_key))
    except BrowserError as error:
        if "Executable doesn't exist" not in str(error):
            raise
        print("The browser isn't installed yet. Run: playwright install chromium")
        return 1
    if not len(store):
        print("No venues were found, so no file was written.")
        return 1
    print(f"Saved {len(store)} venues to {args.output}")
    if problems:
        print(f"{problems} problem(s) above, so the list may be incomplete.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
