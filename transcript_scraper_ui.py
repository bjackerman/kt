#!/usr/bin/env python3
"""Streamlit UI for transcript scraping with staging, logs, and datastore browsing.

Run:
    streamlit run transcript_scraper_ui.py
"""

from __future__ import annotations

import queue
import sqlite3
import threading
import time
from dataclasses import asdict
from pathlib import Path
from typing import Dict, List

import pandas as pd
import streamlit as st

from scrape_full_text_minutes import EpisodeTranscriptRow, persist_rows_to_sqlite, scrape_transcripts


st.set_page_config(page_title="Kill Tony Transcript Scraper", layout="wide")
st.title("Kill Tony Transcript Scraper Console")


def _init_state() -> None:
    defaults = {
        "event_queue": queue.Queue(),
        "worker": None,
        "running": False,
        "logs": [],
        "progress": {"done": 0, "total": 0},
        "staged_rows": [],
        "last_error": None,
        "last_commit_count": None,
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def _drain_events() -> None:
    event_queue: queue.Queue = st.session_state.event_queue
    while True:
        try:
            event = event_queue.get_nowait()
        except queue.Empty:
            break

        etype = event.get("type")
        if etype == "log":
            st.session_state.logs.append(event["message"])
        elif etype == "progress":
            st.session_state.progress = {"done": event["done"], "total": event["total"]}
        elif etype == "complete":
            st.session_state.staged_rows = event["rows"]
            st.session_state.running = False
        elif etype == "error":
            st.session_state.last_error = event["message"]
            st.session_state.running = False


def _run_scrape(limit: int, lang: str) -> None:
    event_queue: queue.Queue = st.session_state.event_queue

    def on_log(msg: str) -> None:
        event_queue.put({"type": "log", "message": msg})

    def on_progress(done: int, total: int) -> None:
        event_queue.put({"type": "progress", "done": done, "total": total})

    try:
        rows = scrape_transcripts(limit=limit, lang=lang, on_log=on_log, on_progress=on_progress)
        event_queue.put({"type": "complete", "rows": [asdict(r) for r in rows]})
    except Exception as exc:
        event_queue.put({"type": "error", "message": f"{type(exc).__name__}: {exc}"})


def _query_table(sqlite_path: str, sql: str) -> pd.DataFrame:
    conn = sqlite3.connect(sqlite_path)
    try:
        return pd.read_sql_query(sql, conn)
    finally:
        conn.close()


_init_state()
_drain_events()

with st.sidebar:
    st.header("Scrape Options")
    limit = st.number_input("Episode limit", min_value=1, max_value=5000, value=25, step=1)
    lang = st.text_input("Transcript language", value="en")
    sqlite_path = st.text_input("SQLite path", value="kill_tony.db")

    start_disabled = st.session_state.running
    if st.button("Start scraping", disabled=start_disabled, use_container_width=True):
        st.session_state.logs = []
        st.session_state.last_error = None
        st.session_state.last_commit_count = None
        st.session_state.staged_rows = []
        st.session_state.progress = {"done": 0, "total": 0}
        st.session_state.running = True

        worker = threading.Thread(target=_run_scrape, args=(int(limit), lang), daemon=True)
        st.session_state.worker = worker
        worker.start()

    if st.button("Clear staged data", use_container_width=True):
        st.session_state.staged_rows = []
        st.session_state.last_commit_count = None

col1, col2 = st.columns([2, 1])
with col1:
    st.subheader("Scrape Status")
    progress = st.session_state.progress
    total = progress["total"]
    done = progress["done"]
    progress_ratio = (done / total) if total else 0.0
    st.progress(progress_ratio, text=f"Processed {done} / {total} episodes")

    if st.session_state.running:
        st.info("Scrape is running. This page auto-refreshes every second.")
    elif st.session_state.last_error:
        st.error(st.session_state.last_error)
    elif st.session_state.staged_rows:
        st.success(f"Scrape complete: {len(st.session_state.staged_rows)} staged transcript rows")

with col2:
    st.subheader("Actions")
    if st.button("Commit staged rows to datastore", disabled=not st.session_state.staged_rows):
        rows = [EpisodeTranscriptRow(**row) for row in st.session_state.staged_rows]
        inserted = persist_rows_to_sqlite(rows, sqlite_path=sqlite_path)
        st.session_state.last_commit_count = inserted

    if st.session_state.last_commit_count is not None:
        st.success(f"Committed {st.session_state.last_commit_count} new rows to {sqlite_path}")

st.subheader("Real-time Logs")
st.code("\n".join(st.session_state.logs[-300:]) or "(no logs yet)", language="text")

st.subheader("Staged data (review before commit)")
st.caption("These rows are in memory only until you click commit.")
if st.session_state.staged_rows:
    staged_df = pd.DataFrame(st.session_state.staged_rows)
    episode_filter = st.text_input("Filter staged rows by episode title contains", value="")
    if episode_filter:
        staged_df = staged_df[staged_df["episode_title"].fillna("").str.contains(episode_filter, case=False)]
    st.dataframe(staged_df, use_container_width=True, height=350)
    st.download_button("Download staged CSV", staged_df.to_csv(index=False).encode("utf-8"), "staged_transcripts.csv")
else:
    st.write("No staged rows yet.")

st.subheader("Datastore view")
if Path(sqlite_path).exists():
    row_limit = st.number_input("Rows to display", min_value=10, max_value=5000, value=100, step=10)
    try:
        table_df = _query_table(
            sqlite_path,
            f"""
            SELECT transcript_row_id, episode_number, episode_title, youtube_video_id,
                   minute_index, start_seconds, duration_seconds, text, scraped_at
            FROM EpisodeTranscriptMinutes
            ORDER BY transcript_row_id DESC
            LIMIT {int(row_limit)}
            """,
        )
        st.dataframe(table_df, use_container_width=True, height=350)
    except Exception as exc:
        st.warning(f"Could not read EpisodeTranscriptMinutes: {type(exc).__name__}: {exc}")
else:
    st.info(f"SQLite file not found: {sqlite_path}")

if st.session_state.running:
    time.sleep(1)
    st.rerun()
