#!/usr/bin/env python3
"""Scrape RateTony episode pages and export full minute-level transcript text.

This module supports both CLI use and UI-driven orchestration.
"""

from __future__ import annotations

import argparse
import csv
import re
import sqlite3
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Callable, Dict, Iterable, List, Optional, Sequence
from urllib.parse import parse_qs, urlparse

from ratetony_scraper import (
    ROBOTS_URL,
    SITEMAP_URL,
    classify_url,
    fetch_text,
    is_allowed_path,
    parse_episode_page,
    parse_robots_disallow,
    parse_sitemap,
)

def _get_transcript_api_client():
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
    except Exception as exc:  # pragma: no cover
        raise RuntimeError(
            "Missing dependency 'youtube-transcript-api'. Install with: pip install youtube-transcript-api"
        ) from exc
    return YouTubeTranscriptApi()


@dataclass
class EpisodeTranscriptRow:
    episode_url: str
    episode_number: Optional[int]
    episode_title: Optional[str]
    youtube_url: str
    youtube_video_id: str
    minute_index: int
    start_seconds: float
    duration_seconds: float
    text: str
    scraped_at: str


LogFn = Optional[Callable[[str], None]]
ProgressFn = Optional[Callable[[int, int], None]]


def extract_youtube_video_id(url: str) -> Optional[str]:
    parsed = urlparse(url)
    host = (parsed.netloc or "").lower()

    if host.endswith("youtu.be"):
        return parsed.path.strip("/") or None

    if "youtube.com" in host:
        qs = parse_qs(parsed.query)
        if "v" in qs and qs["v"]:
            return qs["v"][0]
        m = re.match(r"/embed/([^/]+)", parsed.path)
        if m:
            return m.group(1)

    return None


def extract_youtube_url_from_html(html: str) -> Optional[str]:
    patterns = [
        r"https?://(?:www\.)?youtube\.com/watch\?v=[^\"'\s<]+",
        r"https?://(?:www\.)?youtu\.be/[^\"'\s<]+",
        r"https?://(?:www\.)?youtube\.com/embed/[^\"'\s<]+",
    ]
    for pattern in patterns:
        match = re.search(pattern, html)
        if match:
            return match.group(0)
    return None


def fetch_episode_pages(limit: Optional[int]) -> List[Dict[str, object]]:
    robots = fetch_text(ROBOTS_URL)
    blocked = parse_robots_disallow(robots)

    sitemap = fetch_text(SITEMAP_URL)
    entries = [
        e
        for e in parse_sitemap(sitemap)
        if classify_url(e.loc) == "episode" and is_allowed_path(e.loc, blocked)
    ]

    if limit:
        entries = entries[:limit]

    output: List[Dict[str, object]] = []
    for entry in entries:
        html = fetch_text(entry.loc)
        episode = parse_episode_page(html, entry.loc, sitemap_lastmod=entry.lastmod)
        extracted_url = extract_youtube_url_from_html(html)
        if extracted_url:
            episode["youtube_url"] = extracted_url
        output.append(episode)
    return output


def fetch_transcript_rows(episode: Dict[str, object], lang: str) -> List[EpisodeTranscriptRow]:
    youtube_url = str(episode.get("youtube_url") or "").strip()
    if not youtube_url:
        return []

    video_id = extract_youtube_video_id(youtube_url)
    if not video_id:
        return []

    transcript = _get_transcript_api_client().fetch(video_id, languages=[lang, "en"])
    scraped_at = datetime.now(timezone.utc).isoformat()

    rows: List[EpisodeTranscriptRow] = []
    for item in transcript:
        start_seconds = float(getattr(item, "start", 0.0))
        rows.append(
            EpisodeTranscriptRow(
                episode_url=str(episode.get("canonical_url") or ""),
                episode_number=episode.get("episode_number") if isinstance(episode.get("episode_number"), int) else None,
                episode_title=str(episode.get("title") or "").strip() or None,
                youtube_url=youtube_url,
                youtube_video_id=video_id,
                minute_index=int(start_seconds // 60),
                start_seconds=start_seconds,
                duration_seconds=float(getattr(item, "duration", 0.0)),
                text=str(getattr(item, "text", "") or "").strip(),
                scraped_at=scraped_at,
            )
        )
    return rows


def scrape_transcripts(
    limit: Optional[int],
    lang: str = "en",
    on_log: LogFn = None,
    on_progress: ProgressFn = None,
) -> List[EpisodeTranscriptRow]:
    episodes = fetch_episode_pages(limit)
    total = len(episodes)
    all_rows: List[EpisodeTranscriptRow] = []

    if on_log:
        on_log(f"Discovered {total} episodes to process")

    for idx, episode in enumerate(episodes, start=1):
        episode_url = str(episode.get("canonical_url") or "")
        if on_progress:
            on_progress(idx, total)
        if on_log:
            on_log(f"[{idx}/{total}] Scraping transcript: {episode_url}")

        try:
            rows = fetch_transcript_rows(episode, lang)
            all_rows.extend(rows)
            if on_log:
                on_log(f"  -> captured {len(rows)} transcript rows")
        except Exception as exc:
            if on_log:
                on_log(f"  -> skipped ({type(exc).__name__}: {exc})")

    if on_log:
        on_log(f"Completed. Total rows: {len(all_rows)}")

    return all_rows


def export_csv(rows: Sequence[EpisodeTranscriptRow], out: str) -> None:
    fieldnames = [
        "episode_url",
        "episode_number",
        "episode_title",
        "youtube_url",
        "youtube_video_id",
        "minute_index",
        "start_seconds",
        "duration_seconds",
        "text",
        "scraped_at",
    ]

    with open(out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(asdict(row))


def persist_rows_to_sqlite(rows: Iterable[EpisodeTranscriptRow], sqlite_path: str = "kill_tony.db") -> int:
    rows = list(rows)
    conn = sqlite3.connect(sqlite_path)
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS EpisodeTranscriptMinutes (
                transcript_row_id INTEGER PRIMARY KEY AUTOINCREMENT,
                episode_url TEXT NOT NULL,
                episode_number INTEGER,
                episode_title TEXT,
                youtube_url TEXT NOT NULL,
                youtube_video_id TEXT NOT NULL,
                minute_index INTEGER NOT NULL,
                start_seconds REAL NOT NULL,
                duration_seconds REAL NOT NULL,
                text TEXT NOT NULL,
                scraped_at TEXT NOT NULL,
                UNIQUE(youtube_video_id, start_seconds, text)
            )
            """
        )
        conn.executemany(
            """
            INSERT OR IGNORE INTO EpisodeTranscriptMinutes (
                episode_url, episode_number, episode_title, youtube_url, youtube_video_id,
                minute_index, start_seconds, duration_seconds, text, scraped_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    row.episode_url,
                    row.episode_number,
                    row.episode_title,
                    row.youtube_url,
                    row.youtube_video_id,
                    row.minute_index,
                    row.start_seconds,
                    row.duration_seconds,
                    row.text,
                    row.scraped_at,
                )
                for row in rows
            ],
        )
        conn.commit()
        return conn.execute("SELECT changes()").fetchone()[0]
    finally:
        conn.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Export full minute-level text from episode transcripts")
    parser.add_argument("--limit", type=int, default=3, help="How many episode pages to scrape")
    parser.add_argument("--lang", default="en", help="Preferred transcript language")
    parser.add_argument("--out", default="full_text_minutes.csv", help="Output CSV path")
    parser.add_argument(
        "--sqlite",
        default=None,
        help="Optional SQLite file path. When set, rows are inserted into EpisodeTranscriptMinutes after CSV export.",
    )
    args = parser.parse_args()

    rows = scrape_transcripts(args.limit, args.lang, on_log=print)
    export_csv(rows, args.out)
    print(f"Exported {len(rows)} transcript rows -> {args.out}")

    if args.sqlite:
        inserted = persist_rows_to_sqlite(rows, sqlite_path=args.sqlite)
        print(f"Inserted {inserted} new rows into {args.sqlite}:EpisodeTranscriptMinutes")


if __name__ == "__main__":
    main()
