# Track Specification: Scrape and Catalog High-Level Metadata

## Overview
This track focuses on populating the Kill Tony Database with high-level metadata for all available episodes (from Episode 1 up to the most recent). This metadata serves as the skeleton for the entire project, enabling basic search and providing the foundation for more granular joke-level analysis.

## Objectives
- Extract metadata for all 700+ episodes from reliable sources.
- Standardize the data format for consistent database entry.
- Ensure the internal database reflects the complete and verified history of the show.

## Scope
- **Sources:** `killtonydb.com` API and YouTube Data API v3.
- **Fields:** Episode number, title, release date, guests, regulars, YouTube URL, and description.
- **Verification:** Ensure no duplicates and that episode numbers are correctly mapped.

## Requirements
- Use the existing `kill_tony_toolkit.py` as the base for data extraction.
- Implement a merging logic that prioritizes high-quality data from `killtonydb.com`.
- Handle pagination or bulk fetching to cover the entire back catalog.
- Update the SQLite database (`kill_tony.db`) with the scraped data.

## Success Criteria
- The `Episodes` table in the database contains entries for all valid show episodes.
- No missing episode numbers in the sequence (where data is available).
- All performers (guests/regulars) are correctly linked to their respective episodes.
