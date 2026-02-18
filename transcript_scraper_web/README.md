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

## API routes expected by the UI

The current UI calls these endpoints and expects JSON responses:

- `POST /api/scrape/start`
- `GET /api/scrape/status`
- `POST /api/scrape/commit`
- `POST /api/datastore/query`

Wire these routes to your Python scraping process (e.g., via FastAPI bridge or Next.js server actions that spawn Python).
