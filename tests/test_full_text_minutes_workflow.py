import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scrape_full_text_minutes import EpisodeTranscriptRow, persist_rows_to_sqlite, scrape_transcripts


def test_scrape_transcripts_aggregates_and_reports(monkeypatch):
    episodes = [
        {"canonical_url": "https://example/1"},
        {"canonical_url": "https://example/2"},
    ]

    def fake_pages(limit):
        return episodes[:limit]

    def fake_rows(ep, lang):
        return [
            EpisodeTranscriptRow(
                episode_url=ep["canonical_url"],
                episode_number=1,
                episode_title="Test",
                youtube_url="https://youtube.com/watch?v=abc",
                youtube_video_id="abc",
                minute_index=0,
                start_seconds=0.0,
                duration_seconds=5.0,
                text="hello",
                scraped_at="2026-01-01T00:00:00Z",
            )
        ]

    monkeypatch.setattr("scrape_full_text_minutes.fetch_episode_pages", fake_pages)
    monkeypatch.setattr("scrape_full_text_minutes.fetch_transcript_rows", fake_rows)

    logs = []
    progress = []
    rows = scrape_transcripts(2, on_log=logs.append, on_progress=lambda d, t: progress.append((d, t)))

    assert len(rows) == 2
    assert progress == [(1, 2), (2, 2)]
    assert any("Completed. Total rows: 2" in line for line in logs)


def test_persist_rows_to_sqlite_deduplicates(tmp_path):
    db_path = tmp_path / "test.db"
    row = EpisodeTranscriptRow(
        episode_url="https://example/1",
        episode_number=1,
        episode_title="Episode",
        youtube_url="https://youtube.com/watch?v=abc",
        youtube_video_id="abc",
        minute_index=0,
        start_seconds=0.0,
        duration_seconds=1.0,
        text="hello",
        scraped_at="2026-01-01T00:00:00Z",
    )

    inserted_first = persist_rows_to_sqlite([row], sqlite_path=str(db_path))
    inserted_second = persist_rows_to_sqlite([row], sqlite_path=str(db_path))

    assert inserted_first == 1
    assert inserted_second == 0
