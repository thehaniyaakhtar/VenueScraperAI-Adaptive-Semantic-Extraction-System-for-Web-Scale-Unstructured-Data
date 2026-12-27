"""Open listing pages with Crawl4AI and extract venues with a Groq model."""

import json
import warnings
from dataclasses import dataclass, field

import litellm
from crawl4ai import (
    BrowserConfig,
    CacheMode,
    CrawlerRunConfig,
    DefaultMarkdownGenerator,
    LLMConfig,
    LLMExtractionStrategy,
)

import config
from models.venue import Venue

# Hide messages from inside the libraries that users can do nothing about.
litellm.suppress_debug_info = True
warnings.filterwarnings("ignore", message="Pydantic serializer warnings")

INSTRUCTION = (
    "List every wedding or event venue on this page. Copy names, prices and "
    "capacities exactly as written. Leave a field empty if the page doesn't show "
    "it. Never guess or invent a venue. A hotel with several halls is several "
    "entries. Ignore menus, adverts, filters and articles. If there are no "
    "venues, return an empty list."
)


class PageError(Exception):
    """The page could not be opened or read."""


@dataclass
class Page:
    text: str
    items: list[dict] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


def get_browser_config(headless: bool = True) -> BrowserConfig:
    return BrowserConfig(
        browser_type="chromium",
        headless=headless,
        user_agent=config.USER_AGENT,
        verbose=False,
    )


def get_llm_strategy(api_key: str) -> LLMExtractionStrategy:
    return LLMExtractionStrategy(
        llm_config=LLMConfig(
            provider=f"groq/{config.GROQ_MODEL}",
            api_token=api_key,
            base_url=config.GROQ_BASE_URL,
            backoff_base_delay=config.RETRY_DELAY_SECONDS,
            backoff_max_attempts=config.RETRY_ATTEMPTS,
        ),
        schema=Venue.model_json_schema(),
        extraction_type="schema",
        instruction=INSTRUCTION,
        input_format="markdown",
        chunk_token_threshold=config.CHUNK_TOKENS,
        overlap_rate=0.1,
        extra_args={
            "temperature": 0,
            "max_tokens": config.MAX_OUTPUT_TOKENS,
            # Copying details out of a page needs little reasoning. Ignored by
            # models that don't have this setting.
            "reasoning_effort": "low",
        },
    )


def get_run_config(strategy: LLMExtractionStrategy) -> CrawlerRunConfig:
    return CrawlerRunConfig(
        extraction_strategy=strategy,
        css_selector=config.CSS_SELECTOR,
        excluded_tags=["nav", "footer", "form", "script", "style"],
        # Links and images are most of a listing page and hold no venue details.
        markdown_generator=DefaultMarkdownGenerator(
            options={"ignore_links": True, "ignore_images": True}
        ),
        check_robots_txt=True,
        cache_mode=CacheMode.BYPASS,
        verbose=False,
    )


def page_url(url: str, number: int, style: str) -> str:
    """Address of page `number`. `style` is 'query' (?page=2) or 'path' (/page/2/)."""
    if number == 1:
        return url
    if style == "path":
        return f"{url.rstrip('/')}/page/{number}/"
    return f"{url}{'&' if '?' in url else '?'}page={number}"


async def fetch_page(crawler, url: str, run_config: CrawlerRunConfig) -> Page:
    result = await crawler.arun(url=url, config=run_config)
    if not result.success:
        raise PageError(result.error_message or f"status {result.status_code}")
    if result.status_code and result.status_code >= 400:
        raise PageError(f"the site answered with status {result.status_code}")

    page = Page(text=result.markdown.raw_markdown if result.markdown else "")
    for item in json.loads(result.extracted_content or "[]"):
        if not isinstance(item, dict):
            continue
        if item.get("error"):
            page.errors.append(str(item.get("content", "unknown error")))
        else:
            page.items.append(item)
    return page
