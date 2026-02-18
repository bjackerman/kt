import sys
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import transcript_scraper_api as api
from scrape_full_text_minutes import EpisodeTranscriptRow


def _sample_row() -> EpisodeTranscriptRow:
    return EpisodeTranscriptRow(
        episode_url="https://example/1",
        episode_number=1,
        episode_title="Episode 1",
        youtube_url="https://youtube.com/watch?v=abc",
        youtube_video_id="abc",
        minute_index=0,
        start_seconds=0.0,
        duration_seconds=5.0,
        text="hello",
        scraped_at="2026-01-01T00:00:00Z",
    )


def test_health_and_status_contract():
    client = TestClient(api.app)

    health = client.get("/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok"}

    status = client.get("/scrape/status")
    assert status.status_code == 200
    payload = status.json()
    assert set(payload.keys()) == {"running", "complete", "logs", "progress", "rows", "error"}


def test_start_status_and_commit_flow(monkeypatch):
    rows = [_sample_row()]

    def fake_scrape_transcripts(limit, lang, on_log=None, on_progress=None):
        if on_log:
            on_log("started")
        if on_progress:
            on_progress(1, 1)
        return rows

    monkeypatch.setattr(api, "scrape_transcripts", fake_scrape_transcripts)

    persisted = {}

    def fake_persist_rows_to_sqlite(input_rows, sqlite_path="kill_tony.db"):
        persisted["count"] = len(list(input_rows))
        persisted["sqlite_path"] = sqlite_path
        return persisted["count"]

    monkeypatch.setattr(api, "persist_rows_to_sqlite", fake_persist_rows_to_sqlite)

    client = TestClient(api.app)

    start = client.post("/scrape/start", json={"limit": 1, "lang": "en"})
    assert start.status_code == 200
    assert start.json()["started"] is True

    for _ in range(40):
        status = client.get("/scrape/status")
        payload = status.json()
        if payload["complete"]:
            break
    else:
        raise AssertionError("scrape did not complete in time")

    assert payload["error"] is None
    assert payload["rows"]
    assert payload["progress"] == {"done": 1, "total": 1}

    commit = client.post("/scrape/commit", json={"sqlitePath": "test.db"})
    assert commit.status_code == 200
    assert commit.json() == {"inserted": 1}
    assert persisted == {"count": 1, "sqlite_path": "test.db"}
