#!/usr/bin/env python3
"""FastAPI backend for transcript scraping workflows used by the Next.js console."""

from __future__ import annotations

import sqlite3
import threading
from dataclasses import asdict
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from scrape_full_text_minutes import EpisodeTranscriptRow, persist_rows_to_sqlite, scrape_transcripts


class StartScrapeRequest(BaseModel):
    limit: int = Field(default=25, ge=1, le=5000)
    lang: str = Field(default="en", min_length=1)


class CommitRequest(BaseModel):
    sqlitePath: str = "kill_tony.db"


class QueryRequest(BaseModel):
    sqlitePath: str = "kill_tony.db"
    rowLimit: int = Field(default=100, ge=1, le=5000)


class ScrapeState:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.running = False
        self.complete = False
        self.logs: List[str] = []
        self.progress: Dict[str, int] = {"done": 0, "total": 0}
        self.rows: List[Dict[str, Any]] = []
        self.error: Optional[str] = None

    def reset_for_run(self) -> None:
        self.running = True
        self.complete = False
        self.logs = []
        self.progress = {"done": 0, "total": 0}
        self.rows = []
        self.error = None


app = FastAPI(title="Kill Tony Transcript Scraper API", version="1.0.0")
state = ScrapeState()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _run_scrape(limit: int, lang: str) -> None:
    def on_log(msg: str) -> None:
        with state.lock:
            state.logs.append(msg)

    def on_progress(done: int, total: int) -> None:
        with state.lock:
            state.progress = {"done": done, "total": total}

    try:
        rows = scrape_transcripts(limit=limit, lang=lang, on_log=on_log, on_progress=on_progress)
        serialized = [asdict(row) for row in rows]
        with state.lock:
            state.rows = serialized
            state.complete = True
            state.running = False
    except Exception as exc:  # pragma: no cover - defensive path
        with state.lock:
            state.error = f"{type(exc).__name__}: {exc}"
            state.running = False
            state.complete = False


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.post("/scrape/start")
def start_scrape(payload: StartScrapeRequest) -> Dict[str, Any]:
    with state.lock:
        if state.running:
            raise HTTPException(status_code=409, detail="Scrape already running")
        state.reset_for_run()

    worker = threading.Thread(target=_run_scrape, args=(payload.limit, payload.lang), daemon=True)
    worker.start()

    return {"started": True, "limit": payload.limit, "lang": payload.lang}


@app.get("/scrape/status")
def scrape_status() -> Dict[str, Any]:
    with state.lock:
        return {
            "running": state.running,
            "complete": state.complete,
            "logs": list(state.logs),
            "progress": dict(state.progress),
            "rows": list(state.rows),
            "error": state.error,
        }


@app.post("/scrape/commit")
def commit_scrape(payload: CommitRequest) -> Dict[str, int]:
    with state.lock:
        staged_rows = [EpisodeTranscriptRow(**row) for row in state.rows]

    inserted = persist_rows_to_sqlite(staged_rows, sqlite_path=payload.sqlitePath)
    return {"inserted": inserted}


@app.post("/datastore/query")
def query_datastore(payload: QueryRequest) -> Dict[str, Any]:
    conn = sqlite3.connect(payload.sqlitePath)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            """
            SELECT transcript_row_id, episode_number, episode_title, youtube_video_id,
                   minute_index, start_seconds, duration_seconds, text, scraped_at
            FROM EpisodeTranscriptMinutes
            ORDER BY transcript_row_id DESC
            LIMIT ?
            """,
            (payload.rowLimit,),
        ).fetchall()
        return {"rows": [dict(row) for row in rows]}
    finally:
        conn.close()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8001)
