# VenueScraper AI

Turns wedding venue listing pages into a clean CSV file. A language model reads the page the
way a person would, so there are no page-specific selectors to rewrite when a site changes
its design.

**Built with:** Python, Crawl4AI, Playwright, Groq (GPT-OSS 120B), Pydantic, asyncio

```text
listing page ──> browser ──> plain text ──> small pieces ──> Groq model
                                                                 │
CSV file <── merge duplicates <── check against the page <───────┘
```

## What makes it reliable

- **Catches invented venues.** Language models sometimes fill gaps with believable entries. A
  venue is saved only if its name really appears on the page. Anything left out is listed
  with the reason.
- **Knows when to stop.** Some sites ignore the page number and show the same venues again.
  The scraper notices when a page adds nothing new and moves on.
- **Merges repeats.** Pieces of a page overlap so no venue is cut in half. Copies are combined,
  and each fills in what the other was missing.
- **Works within Groq's limits.** Pages are split up, and refused requests are retried.
- **Keeps partial results.** The file is saved after every page.

## Run it

You need Python 3.10 or newer and a [Groq API key](https://console.groq.com/keys).

```bash
git clone https://github.com/thehaniyaakhtar/VenueScraperAI-Adaptive-Semantic-Extraction-System-for-Web-Scale-Unstructured-Data.git venuescraper
cd venuescraper
python -m venv .venv
.venv\Scripts\activate          # Windows; on Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

Copy `.env.example` to `.env`, add your key, then:

```bash
python main.py                              # Mumbai banquet halls from VenueLook
python main.py --city mumbai pune delhi     # several cities
python main.py --url https://example.com/venues --pages 5
```

| Option | Meaning |
| --- | --- |
| `--city` | One or more cities on VenueLook |
| `--url` | One or more listing pages from any site, instead of `--city` |
| `--pages` | Most pages to read for each listing (default 1) |
| `--page-style` | `query` for `?page=2`, `path` for `/page/2/` |
| `--output` | File to write (default `venues.csv`) |
| `--show-browser` | Watch the browser work |

## Output

| Column | Example |
| --- | --- |
| `name` | Lotus Banquets |
| `hall` | Pearl |
| `location` | Andheri East, Mumbai |
| `price` | Rs. 850 per plate |
| `capacity` | 150-1200 |
| `rating` | 4.7 |
| `reviews` | 1204 |
| `description` | Air-conditioned hall with catering and parking |

To collect other details, add a field with a description to `models/venue.py`. The model is
told about it automatically and it becomes a new column.

## Code

| File | Job |
| --- | --- |
| `main.py` | Command line and the page-by-page loop |
| `config.py` | Model, limits and default site |
| `models/venue.py` | The fields of a venue, and tidying of values |
| `utils/scraper_utils.py` | Opening pages and extracting venues |
| `utils/data_utils.py` | Checking, merging and saving venues |

## Tests

```bash
python -m unittest discover -s tests
```

They run the whole scraper in a real browser against a small local venue site and a stand-in
for Groq, so no key is needed.

## Limits

- VenueLook shows the same first 30 or so venues whatever page number is requested. Use more
  cities to get more venues.
- The name check catches invented venues, not a wrong price or capacity on a real one.
- Groq's free limits allow roughly one or two pieces of a page per minute.

## Responsible use

The scraper identifies itself, checks each site's `robots.txt`, and waits between pages. It
doesn't try to get around blocks. Read a site's terms before collecting its data.
