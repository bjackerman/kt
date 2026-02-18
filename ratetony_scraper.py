#!/usr/bin/env python3
"""Dedicated scraper for https://www.ratetony.com episode metadata.

Important scope: this scraper intentionally excludes member-generated data
(ratings, rankings, minute votes, and member profile scraping).
"""

from __future__ import annotations

import argparse
import csv
import html
import json
import re
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable, Dict, Iterable, List, Optional
from urllib.error import URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

BASE_URL = "https://www.ratetony.com"
ROBOTS_URL = f"{BASE_URL}/robots.txt"
SITEMAP_URL = f"{BASE_URL}/sitemap.xml"
USER_AGENT = "kill-tony-research-bot/1.0 (+https://example.local)"


@dataclass
class SitemapEntry:
    loc: str
    lastmod: Optional[str] = None


def fetch_text(url: str, timeout: int = 20) -> str:
    req = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(req, timeout=timeout) as response:
        return response.read().decode("utf-8", errors="replace")


def parse_robots_disallow(robots_text: str) -> List[str]:
    disallow: List[str] = []
    active_for_all = False
    for raw_line in robots_text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        lower = line.lower()
        if lower.startswith("user-agent:"):
            agent = line.split(":", 1)[1].strip()
            active_for_all = agent == "*"
            continue
        if active_for_all and lower.startswith("disallow:"):
            path = line.split(":", 1)[1].strip()
            if path:
                disallow.append(path)
    return disallow


def is_allowed_path(url: str, disallow_paths: Iterable[str]) -> bool:
    path = urlparse(url).path or "/"
    for blocked in disallow_paths:
        if blocked != "/" and path.startswith(blocked):
            return False
    return True


def parse_sitemap(xml_text: str) -> List[SitemapEntry]:
    root = ET.fromstring(xml_text)
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    entries: List[SitemapEntry] = []
    for url_node in root.findall("sm:url", ns):
        loc = url_node.findtext("sm:loc", default="", namespaces=ns).strip()
        if not loc:
            continue
        lastmod = url_node.findtext("sm:lastmod", default=None, namespaces=ns)
        entries.append(SitemapEntry(loc=loc, lastmod=lastmod))
    return entries


def classify_url(url: str) -> str:
    path = urlparse(url).path.strip("/")
    if path.startswith("episode/"):
        return "episode"
    return "other"


def parse_episode_url(url: str) -> Optional[Dict[str, str]]:
    match = re.search(r"/episode/([^/]+)/([^/]+)/?$", url)
    if not match:
        return None
    return {"ratetony_episode_id": match.group(1), "slug": match.group(2)}


def _extract_meta(html_text: str, key: str, attr: str = "name") -> Optional[str]:
    pattern = rf'<meta[^>]+{attr}=["\']{re.escape(key)}["\'][^>]+content=["\']([^"\']+)["\']'
    m = re.search(pattern, html_text, flags=re.IGNORECASE)
    return html.unescape(m.group(1).strip()) if m else None


def _extract_jsonld_objects(html_text: str) -> List[dict]:
    objs = []
    pattern = re.compile(r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>', re.IGNORECASE | re.DOTALL)
    for match in pattern.finditer(html_text):
        raw = match.group(1).strip()
        if not raw:
            continue
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict):
            objs.append(obj)
        elif isinstance(obj, list):
            objs.extend([x for x in obj if isinstance(x, dict)])
    return objs


def _extract_episode_number(text: Optional[str]) -> Optional[int]:
    if not text:
        return None
    m = re.search(r"\bKT\s*#\s*(\d{1,4})\b", text, flags=re.IGNORECASE)
    if m:
        return int(m.group(1))
    m = re.search(r"\b(\d{3,4})\b", text)
    return int(m.group(1)) if m else None


def parse_episode_page(html_text: str, page_url: str, sitemap_lastmod: Optional[str] = None) -> Dict[str, object]:
    info = parse_episode_url(page_url)
    if not info:
        raise ValueError(f"Not a RateTony episode URL: {page_url}")

    description = _extract_meta(html_text, "description")
    og_title = _extract_meta(html_text, "og:title", attr="property")
    title_tag = re.search(r"<title>(.*?)</title>", html_text, flags=re.IGNORECASE | re.DOTALL)
    page_title = html.unescape(title_tag.group(1)).strip() if title_tag else None

    jsonld = _extract_jsonld_objects(html_text)
    podcast = next((o for o in jsonld if o.get("@type") == "PodcastEpisode"), {})

    episode_number = _extract_episode_number(podcast.get("name") or og_title or page_title)
    youtube_url = None
    part_of_series = podcast.get("partOfSeries") if isinstance(podcast, dict) else None
    if isinstance(part_of_series, dict):
        youtube_url = part_of_series.get("url")

    return {
        "ratetony_episode_id": info["ratetony_episode_id"],
        "slug": info["slug"],
        "canonical_url": page_url,
        "sitemap_lastmod": sitemap_lastmod,
        "episode_number": episode_number,
        "title": podcast.get("name") or og_title or page_title,
        "description": podcast.get("description") or description,
        "youtube_url": youtube_url,
        "scraped_at": datetime.now(timezone.utc).isoformat(),
    }


def scrape_ratetony_episodes(
    fetcher: Callable[[str], str] = fetch_text,
    limit_episodes: Optional[int] = None,
    sleep_seconds: float = 0.3,
) -> List[dict]:
    robots_text = fetcher(ROBOTS_URL)
    disallow_paths = parse_robots_disallow(robots_text)

    sitemap_text = fetcher(SITEMAP_URL)
    sitemap_entries = parse_sitemap(sitemap_text)

    episode_entries = [
        e for e in sitemap_entries
        if classify_url(e.loc) == "episode" and is_allowed_path(e.loc, disallow_paths)
    ]

    if limit_episodes is not None:
        episode_entries = episode_entries[:limit_episodes]

    episodes: List[dict] = []
    for entry in episode_entries:
        try:
            html_text = fetcher(entry.loc)
            episodes.append(parse_episode_page(html_text, entry.loc, sitemap_lastmod=entry.lastmod))
            if sleep_seconds:
                time.sleep(sleep_seconds)
        except (URLError, ValueError):
            continue

    return episodes


def export_rows(rows: List[dict], filename: str, fieldnames: List[str]) -> None:
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: row.get(k) for k in fieldnames})


def main() -> None:
    parser = argparse.ArgumentParser(description="Scrape RateTony sitemap and episode metadata")
    parser.add_argument("--limit-episodes", type=int, default=None, help="Limit number of episode pages fetched")
    parser.add_argument("--episodes-out", default="ratetony_episodes.csv")
    args = parser.parse_args()

    episodes = scrape_ratetony_episodes(limit_episodes=args.limit_episodes)

    export_rows(
        episodes,
        args.episodes_out,
        [
            "ratetony_episode_id",
            "slug",
            "canonical_url",
            "sitemap_lastmod",
            "episode_number",
            "title",
            "description",
            "youtube_url",
            "scraped_at",
        ],
    )

    print(f"✓ Episodes: {len(episodes)}")


if __name__ == "__main__":
    main()
