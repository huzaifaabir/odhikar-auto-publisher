"""Find the latest article on odhikar.news/latest/ and extract its headline and URL."""
import logging
import re
import urllib.request
from urllib.parse import unquote

from bs4 import BeautifulSoup

import config

log = logging.getLogger("odhikar.news_fetcher")

ARTICLE_URL_RE = re.compile(config.ARTICLE_PATH_PATTERN)


class NewsFetchError(Exception):
    """Raised when the latest article cannot be located or read."""


def fetch_listing_html(url: str = config.LATEST_URL) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": config.USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=config.REQUEST_TIMEOUT_SECONDS) as resp:
            charset = resp.headers.get_content_charset() or "utf-8"
            return resp.read().decode(charset, errors="replace")
    except Exception as exc:  # network, DNS, HTTP errors
        raise NewsFetchError(f"Could not open {url}: {exc}") from exc


def parse_latest_article(listing_html: str) -> dict:
    """Return {'url', 'headline'} of the first article in the main latest-news list.

    The main list uses <h2> headings. The 'What's Hot' box uses <h4>, so headings
    are searched in <h2> first and only fall back to any article link if needed.
    """
    soup = BeautifulSoup(listing_html, "html.parser")

    for scope in (soup.select("h2 a[href]"), soup.select("a[href]")):
        for anchor in scope:
            href = anchor.get("href", "").strip()
            headline = " ".join(anchor.get_text(" ", strip=True).split())
            if ARTICLE_URL_RE.match(href) and headline:
                log.info("Latest article found: %s", unquote(href))
                return {"url": href, "headline": headline}

    raise NewsFetchError("No article link matching the site's article URL pattern was found.")


def fetch_latest_article() -> dict:
    return parse_latest_article(fetch_listing_html())
