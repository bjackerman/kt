# Transcript Scraper Web Console

This folder contains a React/Next.js rewrite of the Streamlit UI from `transcript_scraper_ui.py`.

## Stack

- Next.js (App Router)
- Tailwind CSS for utility-first layout and spacing
- Material UI (`@mui/material`) for component styling

## Run

```bash
cd transcript_scraper_web
npm install
npm run dev
```

Start the Python backend in another terminal from repo root:

```bash
pip install fastapi uvicorn youtube-transcript-api
python transcript_scraper_api.py
```

The Next.js API routes proxy to `http://127.0.0.1:8001` by default.
You can override this using `SCRAPER_BACKEND_URL`.

## API routes expected by the UI

The UI calls Next.js routes that proxy to the Python backend endpoints:

- `POST /api/scrape/start`
- `GET /api/scrape/status`
- `POST /api/scrape/commit`
- `POST /api/datastore/query`
- `GET /api/backend/health` (connectivity check to Python backend)

Python backend routes:

- `POST /scrape/start`
- `GET /scrape/status`
- `POST /scrape/commit`
- `POST /datastore/query`


### Quick API → Python backend route test

With both services running, verify proxy connectivity:

```bash
curl -i http://127.0.0.1:3000/api/backend/health
```

Expected success response:

```json
{"status":"ok"}
```
Python backend routes:

- `POST /scrape/start`
- `GET /scrape/status`
- `POST /scrape/commit`
- `POST /datastore/query`
