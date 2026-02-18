# Plan: scrape full-text minutes

## Goal
Export minute-level text (`minute_index`, `start_seconds`, `text`) for episode videos discovered from RateTony episode pages.

## CLI Workflow
1. Pull crawl targets from `https://www.ratetony.com/sitemap.xml` and keep only `/episode/...` pages.
2. Parse each episode page metadata to extract the YouTube URL.
3. Resolve the YouTube video ID.
4. Download transcript segments with timestamps.
5. Write one CSV row per transcript segment.

## Install
```bash
python -m pip install youtube-transcript-api streamlit
```

## Execute (CLI)
```bash
python scrape_full_text_minutes.py --limit 10 --out full_text_minutes.csv --sqlite kill_tony.db
```

## Execute (UI)
```bash
streamlit run transcript_scraper_ui.py
```

The UI supports:
- scrape option controls (`limit`, language, sqlite path)
- real-time logs and progress updates
- staged data review before commit
- commit staged rows into SQLite datastore
- browsing existing datastore rows

## Output columns
- `episode_url`
- `episode_number`
- `episode_title`
- `youtube_url`
- `youtube_video_id`
- `minute_index`
- `start_seconds`
- `duration_seconds`
- `text`
- `scraped_at`

## Notes
- Some episodes may not have transcripts or may block transcript access; those are skipped.
- Increase `--limit` once the workflow validates.
