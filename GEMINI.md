# Kill Tony Database Project

This project is a comprehensive data management system for tracking the "Kill Tony" live podcast. It includes tools for data extraction, database loading, and web scraping to maintain a detailed history of episodes, guests, venues, and special events.

## Project Overview

The project aims to provide a structured relational database of "Kill Tony" show data. It supports both SQLite (for local use) and PostgreSQL (for production-like environments). Data is primarily maintained in an Excel master file and synchronized to the database via Python scripts.

### Main Technologies
- **Language:** Python 3.x
- **Libraries:** `pandas`, `sqlite3`, `requests`, `beautifulsoup4`, `psycopg2`
- **Database:** SQLite (default) and PostgreSQL
- **Data Source:** Excel (`.xlsx`), CSV, and YouTube API/Web Scraping

## Project Structure

- `kill_tony_database.xlsx`: The master data file containing all show information.
- `kill_tony_database/`: A directory containing CSV exports from the master Excel file.
  - `Episodes.csv`: Details about each episode (number, title, date, venue).
  - `People.csv`: Information about hosts, regulars, and guests.
  - `Venues.csv` / `Locations.csv`: Geographic data for show recordings.
  - `Special Events.csv`: Markers for significant moments (e.g., Golden Ticket wins).
- `kill_tony_toolkit.py`: The primary CLI tool for managing the project.
- `splitexcel.py`: Utility to export Excel sheets to the `kill_tony_database/` CSV directory.
- `kill_tony_complete.sql`: The database schema definition and example analytical queries.

## Key Commands

### 1. Synchronize Excel to CSV
Before loading data, ensure the CSVs are up to date with the latest Excel changes:
```powershell
python splitexcel.py
```

### 2. Load Data into Database
To load the CSV data into a local SQLite database:
```powershell
python kill_tony_toolkit.py load --sqlite kill_tony.db
```
*Note: To use PostgreSQL, configure `DB_PARAMS` in `kill_tony_toolkit.py` and run without the `--sqlite` flag.*

### 3. Scrape New Episode Data
To fetch the latest episode information from the YouTube channel and killtonydb.com:
```powershell
# Set API key as environment variable (recommended)
$env:YOUTUBE_API_KEY="your_api_key_here"
python kill_tony_toolkit.py scrape
```
*Note: A YouTube Data API v3 key is required for YouTube scraping. The tool will automatically use `killtonydb.com` and merge unique episodes.*

## Database Schema

The database consists of 18 tables including:
- `Episodes`: Core episode metadata.
- `Persons`: Talent registry (Hosts, Regulars, Guests).
- `Venues` & `Locations`: Recording sites.
- `EpisodeParticipants`: Many-to-many mapping of people to episodes with specific roles.
- `SpecialEvents`: Log of specific occurrences like Golden Tickets or Hall of Fame inductions.

Refer to `kill_tony_complete.sql` for the full schema definition.

## Development Guidelines

- **Data Integrity:** Always make primary data changes in the Excel file and use `splitexcel.py` to propagate them.
- **Database Compatibility:** When writing new SQL queries in `kill_tony_toolkit.py`, ensure they are compatible with both SQLite and PostgreSQL or use the `db_execute` helper.
- **Scraping:** Be mindful of API rate limits when using the `scrape` command.
