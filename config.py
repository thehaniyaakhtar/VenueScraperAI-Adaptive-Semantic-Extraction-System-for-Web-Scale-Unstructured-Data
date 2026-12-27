"""Settings you are most likely to change."""

import os

from dotenv import load_dotenv

load_dotenv()

BASE_URL = "https://www.venuelook.com/{city}/banquet-halls"
DEFAULT_CITY = "mumbai"

# The part of the page to read, and the fields a venue must have to be saved.
CSS_SELECTOR = "body"
REQUIRED_KEYS = ["name", "location"]

GROQ_MODEL = os.getenv("GROQ_MODEL") or "openai/gpt-oss-120b"
# Only needed to use a different server, such as the one in the tests.
GROQ_BASE_URL = os.getenv("GROQ_BASE_URL") or None

# Groq's limits are per minute, so pages are sent in small pieces and a refused
# piece is retried after 20, 40 and then 80 seconds.
CHUNK_TOKENS = 1500
MAX_OUTPUT_TOKENS = 3500
RETRY_DELAY_SECONDS = 20
RETRY_ATTEMPTS = 4

DELAY_BETWEEN_PAGES = 2
USER_AGENT = "VenueScraperAI/1.0 (+https://github.com/thehaniyaakhtar)"
