from dataclasses import dataclass
from datetime import datetime, timezone
from functools import lru_cache
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import feedparser
import httpx

from veilleur.config import USER_AGENT


@dataclass
class Article:
    title: str
    summary: str
    url: str
    source_name: str
    source_trusted: bool
    theme: str
    published_at: datetime | None


@lru_cache
def _robots(root: str) -> RobotFileParser:
    parser = RobotFileParser()
    try:
        response = httpx.get(f"{root}/robots.txt", headers={"User-Agent": USER_AGENT}, timeout=10)
        parser.parse(response.text.splitlines() if response.status_code == 200 else [])
    except httpx.HTTPError:
        parser.parse([])
    return parser


def is_allowed(url: str) -> bool:
    parts = urlparse(url)
    return _robots(f"{parts.scheme}://{parts.netloc}").can_fetch(USER_AGENT, url)


def _published(entry) -> datetime | None:
    struct = entry.get("published_parsed") or entry.get("updated_parsed")
    return datetime(*struct[:6], tzinfo=timezone.utc) if struct else None


def collect_rss(source: dict) -> list[Article]:
    response = httpx.get(source["url"], headers={"User-Agent": USER_AGENT}, timeout=15, follow_redirects=True)
    response.raise_for_status()
    feed = feedparser.parse(response.content)
    return [
        Article(
            title=entry.get("title", ""),
            summary=entry.get("summary", ""),
            url=entry.get("link", ""),
            source_name=source["name"],
            source_trusted=source.get("trusted", False),
            theme=source["theme"],
            published_at=_published(entry),
        )
        for entry in feed.entries
    ]


COLLECTORS = {"rss": collect_rss}


def collect(source: dict) -> list[Article]:
    collector = COLLECTORS.get(source["type"])
    if collector is None:
        raise ValueError(f"type de source inconnu : {source['type']}")
    if not is_allowed(source["url"]):
        raise PermissionError(f"robots.txt interdit la collecte : {source['url']}")
    return collector(source)
