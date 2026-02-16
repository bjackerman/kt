# Technology Stack - Kill Tony Database (KTDB)

## Overview
The project is built on a Python-centric stack designed for robust data extraction, processing, and relational storage. It prioritizes flexibility by supporting both local SQLite and production-grade PostgreSQL.

## Core Technologies
- **Programming Language:** Python 3.x
- **Primary Database (Local):** SQLite - used for rapid development and local data persistence.
- **Primary Database (Production):** PostgreSQL - supported via `psycopg2` for scalable, multi-user environments.

## Data Processing & Extraction
- **Data Manipulation:** `pandas` - for handling large CSV/Excel datasets and complex data transformations.
- **Excel Integration:** `openpyxl` (via pandas) - specifically used for synchronizing the master `kill_tony_database.xlsx` file.
- **Web Scraping:** 
    - `requests`: For API and HTTP communication.
    - `BeautifulSoup4`: For parsing HTML content from web sources.

## Future Evolution (Planned)
- **API Layer:** Migration to a dedicated web framework (e.g., **Flask** or **Node.js**) to support the high-fidelity search and "Joke Fingerprint" queries.
- **User Interface:** A custom frontend (web-based) to provide fans and analysts with the "Late Night" aesthetic dashboards and interactive visualizations.

## Architectural Patterns
- **Toolkit Approach:** Centralized CLI logic in `kill_tony_toolkit.py` for managing the full lifecycle (Sync -> Load -> Scrape).
- **Relational Schema:** A highly normalized 18-table schema (defined in `kill_tony_complete.sql`) to ensure data integrity and complex relationship tracking (Performances, SpecialEvents, etc.).
