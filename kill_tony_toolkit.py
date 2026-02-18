#!/usr/bin/env python3
"""
Kill Tony Database - Complete Toolkit
Combines data loading and web scraping functionality
Usage:
    python kill_tony_toolkit.py load     # Load data into database
    python kill_tony_toolkit.py scrape   # Scrape additional episode data
"""

import sys
import sqlite3
import csv
import time
import re
import os



class _RequestsProxy:
    @staticmethod
    def get(*args, **kwargs):
        import requests as _requests
        return _requests.get(*args, **kwargs)


requests = _RequestsProxy()

# ============================================
# DATABASE CONFIGURATION
# ============================================

DB_PARAMS = {
    'dbname': 'kill_tony',
    'user': 'your_username',
    'password': 'your_password',
    'host': 'localhost',
    'port': 5432
}

# SQLite default DB file
SQLITE_DB_FILE = 'kill_tony.db'
# ============================================
# PART 1: DATA LOADER
# ============================================

def connect_db(sqlite_file=None):
    """Create database connection. If sqlite_file is provided, use SQLite, otherwise Postgres."""
    if sqlite_file:
        try:
            conn = sqlite3.connect(sqlite_file)
            conn.row_factory = sqlite3.Row
            return conn
        except Exception as e:
            print(f"Error connecting to SQLite database '{sqlite_file}': {e}")
            return None

    try:
        import psycopg2
        conn = psycopg2.connect(**DB_PARAMS)
        return conn
    except ImportError:
        print("Error: 'psycopg2' not installed. Use --sqlite (default) or install it for Postgres support.")
        return None
    except Exception as e:
        print(f"Error connecting to Postgres database: {e}")
        return None


def db_execute(cursor, sql, params=()):
    """Execute SQL with correct parameter style and syntax for the active DB."""
    # detect sqlite connection
    is_sqlite = False
    try:
        # Get full string representation of the connection type
        conn_str = str(type(cursor.connection)).lower()
        if 'sqlite' in conn_str:
            is_sqlite = True
    except Exception:
        pass

    if is_sqlite:
        # Convert Postgres-style upsert to SQLite-style
        if "ON CONFLICT" in sql and "DO NOTHING" in sql:
            sql = sql.replace("INSERT INTO", "INSERT OR IGNORE INTO")
            # Remove the ON CONFLICT clause
            sql = re.sub(r"ON CONFLICT\s*\(.*?\)\s*DO NOTHING", "", sql, flags=re.IGNORECASE).strip()
        return cursor.execute(sql, params)

    # If NOT sqlite, we assume Postgres (psycopg2) which expects %s
    sql_converted = sql.replace('?', '%s')
    return cursor.execute(sql_converted, params)


def get_last_id(cursor):
    """Return last inserted id in a DB-agnostic way."""
    try:
        val = getattr(cursor, 'lastrowid', None)
        if val:
            return val
    except Exception:
        pass

    try:
        # Postgres: use lastval() to get the last sequence value for this session
        db_execute(cursor, "SELECT lastval()")
        row = cursor.fetchone()
        return row[0] if row else None
    except Exception:
        return None

def load_locations(conn, csv_file='kill_tony_database/Locations.csv'):
    """Load locations from CSV"""
    cursor = conn.cursor()
    with open(csv_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            sql = """
            INSERT INTO Locations (location_id, city, state_region, country)
            VALUES (?, ?, ?, ?)
            ON CONFLICT (location_id) DO NOTHING
            """
            db_execute(cursor, sql, (row['location_id'], row['city'], row['state_region'], row['country']))
    conn.commit()
    print(f"✓ Loaded locations")

def load_venues(conn, csv_file='kill_tony_database/Venues.csv'):
    """Load venues from CSV"""
    cursor = conn.cursor()
    with open(csv_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            sql = """
            INSERT INTO Venues (venue_id, venue_name, location_id, address, notes)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT (venue_id) DO NOTHING
            """
            db_execute(cursor, sql, (row['venue_id'], row['venue_name'], row['location_id'], 
                 row['address'], row['notes']))
    conn.commit()
    print(f"✓ Loaded venues")

def load_people(conn, csv_file='kill_tony_database/People.csv'):
    """Load people from CSV"""
    cursor = conn.cursor()
    person_map = {}

    with open(csv_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Insert person; use integer 0/1 for booleans (SQLite)
            db_execute(
                cursor,
                """
                INSERT INTO Persons (full_name, stage_name, primary_role, is_active)
                VALUES (?, ?, ?, ?)
                ON CONFLICT (full_name) DO NOTHING
                """,
                (row['full_name'], row['stage_name'], row['primary_role'], 
                 1 if row['is_active'] == 'True' else 0)
            )
            # Fetch the ID (whether new or existing)
            db_execute(cursor, "SELECT person_id FROM Persons WHERE full_name = ?", (row['full_name'],))
            person_id = cursor.fetchone()[0]
            person_map[row['full_name']] = person_id

            # Add badges
            badges = row['badges'].split('|') if row['badges'] else []
            # Use appropriate current-date expression for the DB
            now_expr = "DATE('now')" if isinstance(conn, sqlite3.Connection) else "CURRENT_DATE"
            for badge_name in badges:
                sql = f"""
                    INSERT INTO PersonBadgesMap (person_id, badge_id, start_date)
                    SELECT ?, badge_id, {now_expr}
                    FROM PersonBadges
                    WHERE badge_name = ?
                    AND NOT EXISTS (
                        SELECT 1 FROM PersonBadgesMap pbm
                        JOIN PersonBadges pb ON pbm.badge_id = pb.badge_id
                        WHERE pbm.person_id = ? AND pb.badge_name = ?
                    )
                    """
                db_execute(cursor, sql, (person_id, badge_name, person_id, badge_name))

    conn.commit()
    print(f"✓ Loaded {len(person_map)} people with badges")
    return person_map

def load_episodes(conn, person_map, csv_file='kill_tony_database/Episodes.csv'):
    """Load episodes and guests from CSV (supports manual and scraped formats)"""
    cursor = conn.cursor()
    episode_map = {}
    
    if not os.path.exists(csv_file):
        print(f"  Warning: {csv_file} not found. Skipping episode load.")
        return episode_map

    with open(csv_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            release_date = row.get('release_date') if row.get('release_date') else None
            record_date = row.get('record_date') if row.get('record_date') else None
            venue_name = row.get('venue')

            venue_id, location_id = (None, None)
            if venue_name:
                # Get venue_id
                db_execute(
                    cursor,
                    "SELECT venue_id, location_id FROM Venues WHERE venue_name = ?",
                    (venue_name,)
                )
                result = cursor.fetchone()
                venue_id, location_id = result if result else (None, None)

            db_execute(
                cursor,
                """
                INSERT INTO Episodes (episode_number, title, release_date, record_date, 
                                     location_id, venue_id, youtube_url, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT (episode_number) DO NOTHING
                """,
                (row['episode_number'], row['title'], release_date, record_date,
                 location_id, venue_id, row.get('youtube_url'), row.get('description'))
            )
            # Fetch the ID (whether new or existing)
            db_execute(cursor, "SELECT episode_id FROM Episodes WHERE episode_number = ?", (row['episode_number'],))
            episode_id = cursor.fetchone()[0]
            episode_map[int(row['episode_number'])] = episode_id

            # Add guests
            guests_str = row.get('guests', '')
            guests = guests_str.split('|') if guests_str else []
            for idx, guest_name in enumerate(guests, 1):
                person_id = None
                for full_name, pid in person_map.items():
                    if guest_name.lower() in full_name.lower() or full_name.lower() in guest_name.lower():
                        person_id = pid
                        break

                if person_id:
                    db_execute(cursor, "SELECT episode_role_id FROM EpisodeRoles WHERE role_name = 'Guest'")
                    role_row = cursor.fetchone()
                    role_id = role_row[0] if role_row else None

                    db_execute(
                        cursor,
                        """
                        INSERT INTO EpisodeParticipants 
                        (episode_id, person_id, episode_role_id, billing_order, is_panel)
                        VALUES (?, ?, ?, ?, ?)
                        ON CONFLICT (episode_id, person_id) DO NOTHING
                        """,
                        (episode_id, person_id, role_id, idx, 1)
                    )

    conn.commit()
    print(f"✓ Loaded {len(episode_map)} episodes from {csv_file}")
    return episode_map

def load_special_events(conn, episode_map, person_map, csv_file='kill_tony_database/Special Events.csv'):
    """Load special events from CSV"""
    cursor = conn.cursor()

    with open(csv_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            episode_id = episode_map.get(int(row['episode_number']))
            if not episode_id:
                continue

            db_execute(
                cursor,
                "SELECT special_event_type_id FROM SpecialEventTypes WHERE name = ?",
                (row['event_type'],)
            )
            result = cursor.fetchone()
            event_type_id = result[0] if result else None

            person_id = None
            if row['person_name']:
                person_id = person_map.get(row['person_name'])

            timecode_seconds = None
            if row['timecode']:
                try:
                    parts = row['timecode'].split(':')
                    timecode_seconds = int(parts[0]) * 60 + int(parts[1])
                except:
                    pass

            db_execute(
                cursor,
                """
                INSERT INTO SpecialEvents 
                (episode_id, person_id, special_event_type_id, timecode, description)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT (episode_id, person_id, special_event_type_id, timecode) DO NOTHING
                """,
                (episode_id, person_id, event_type_id, timecode_seconds, row['description'])
            )

    conn.commit()
    print(f"✓ Loaded special events")



def load_ratetony_episodes(conn, csv_file='ratetony_episodes.csv'):
    """Load RateTony episode source map and upsert episodes when episode_number exists."""
    cursor = conn.cursor()
    if not os.path.exists(csv_file):
        print(f"  Warning: {csv_file} not found. Skipping RateTony episodes load.")
        return {}

    episode_map = {}
    with open(csv_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            ep_num = row.get('episode_number')
            episode_id = None
            if ep_num:
                try:
                    ep_num = int(ep_num)
                    db_execute(
                        cursor,
                        """
                        INSERT INTO Episodes (episode_number, title, release_date, youtube_url, notes)
                        VALUES (?, ?, NULL, ?, ?)
                        ON CONFLICT (episode_number) DO NOTHING
                        """,
                        (ep_num, row.get('title'), row.get('youtube_url'), row.get('description'))
                    )
                    db_execute(cursor, "SELECT episode_id FROM Episodes WHERE episode_number = ?", (ep_num,))
                    found = cursor.fetchone()
                    episode_id = found[0] if found else None
                except ValueError:
                    ep_num = None

            db_execute(
                cursor,
                """
                INSERT INTO RateTonyEpisodeMap
                (ratetony_episode_id, episode_id, slug, canonical_url, sitemap_lastmod,
                 title, description, youtube_url, scraped_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, COALESCE(?, CURRENT_TIMESTAMP), CURRENT_TIMESTAMP)
                ON CONFLICT (ratetony_episode_id) DO UPDATE SET
                    episode_id = excluded.episode_id,
                    slug = excluded.slug,
                    canonical_url = excluded.canonical_url,
                    sitemap_lastmod = excluded.sitemap_lastmod,
                    title = excluded.title,
                    description = excluded.description,
                    youtube_url = excluded.youtube_url,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    row.get('ratetony_episode_id'),
                    episode_id,
                    row.get('slug'),
                    row.get('canonical_url'),
                    row.get('sitemap_lastmod'),
                    row.get('title'),
                    row.get('description'),
                    row.get('youtube_url'),
                    row.get('scraped_at'),
                )
            )
            if row.get('ratetony_episode_id'):
                episode_map[row['ratetony_episode_id']] = episode_id

    conn.commit()
    print(f"✓ Loaded {len(episode_map)} RateTony episodes from {csv_file}")
    return episode_map


def run_loader(sqlite_file=None, episodes_csv=None):
    """Main loader function"""
    print("Kill Tony Database Loader")
    print("=" * 50)

    conn = connect_db(sqlite_file)
    if not conn:
        return

    try:
        load_locations(conn)
        load_venues(conn)
        person_map = load_people(conn)
        
        # Load episodes from provided path or default
        if episodes_csv:
            episode_map = load_episodes(conn, person_map, csv_file=episodes_csv)
        else:
            episode_map = load_episodes(conn, person_map)
            
        load_special_events(conn, episode_map, person_map)

        # Optional RateTony episode metadata enrichment
        load_ratetony_episodes(conn)

        print("\n" + "=" * 50)
        print("✓ All data loaded successfully!")

    except Exception as e:
        print(f"\nError loading data: {e}")
        conn.rollback()
    finally:
        conn.close()

# ============================================
# PART 2: WEB SCRAPER
# ============================================

def parse_episode_title(title):
    """Parse episode title to extract number and guests"""
    match = re.search(r'#?(\d{3,4})', title)
    episode_number = int(match.group(1)) if match else None

    if '-' in title:
        guest_part = title.split('-', 1)[1].strip()
        guests = [g.strip() for g in re.split(r'[+,&]', guest_part)]
    else:
        guests = []

    return episode_number, guests

def scrape_youtube_channel(api_key):
    """Get episode list from YouTube channel"""
    CHANNEL_ID = "UCwzCMiicL-hBUzyjWiJaseg"
    url = f"https://www.googleapis.com/youtube/v3/search"

    params = {
        'key': api_key,
        'channelId': CHANNEL_ID,
        'part': 'snippet',
        'order': 'date',
        'maxResults': 50,
        'type': 'video'
    }

    episodes = []

    try:
        response = requests.get(url, params=params, timeout=10)

        if response.status_code == 200:
            data = response.json()

            for item in data.get('items', []):
                snippet = item['snippet']
                video_id = item['id']['videoId']
                title = snippet['title']

                episode_number, guests = parse_episode_title(title)

                episodes.append({
                    'episode_number': episode_number,
                    'title': title,
                    'release_date': snippet['publishedAt'][:10],
                    'youtube_url': f"https://www.youtube.com/watch?v={video_id}",
                    'guests': guests,
                })

    except Exception as e:
        print(f"Error scraping YouTube: {e}")

    return episodes

def export_to_csv(episodes, filename='scraped_episodes.csv'):
    """Export scraped episodes to CSV"""
    if not episodes:
        print("No episodes to export")
        return

    with open(filename, 'w', newline='', encoding='utf-8') as f:
        fieldnames = ['episode_number', 'title', 'release_date', 'guests', 'regulars', 'youtube_url', 'description']
        writer = csv.DictWriter(f, fieldnames=fieldnames)

        writer.writeheader()
        for ep in episodes:
            row = ep.copy()
            if isinstance(row.get('guests'), list):
                row['guests'] = '|'.join(row['guests'])
            if isinstance(row.get('regulars'), list):
                row['regulars'] = '|'.join(row['regulars'])
            writer.writerow(row)

    print(f"✓ Exported {len(episodes)} episodes to {filename}")

def scrape_killtonydb():
    """Scrape episodes from killtonydb.com API with pagination"""
    print("Scraping killtonydb.com API...")
    base_url = "https://killtonydb.com/api/episodes"
    episodes = []
    page = 1
    
    while True:
        try:
            print(f"  Fetching page {page}...", end='\r')
            response = requests.get(f"{base_url}?page={page}", timeout=15)
            
            if response.status_code == 200:
                data = response.json()
                episodes_data = data.get('episodes', [])
                
                if not episodes_data:
                    break
                
                for item in episodes_data:
                    # Map API fields to our internal format
                    # Extract names from nested person object
                    guests = [g.get('person', {}).get('name') for g in item.get('guestHosts', []) 
                              if g.get('person', {}).get('name')]
                    
                    # We could also track regulars from the API
                    regulars = [r.get('person', {}).get('name') for r in item.get('regulars', [])
                               if r.get('person', {}).get('name')]
                    
                    episodes.append({
                        'episode_number': item.get('episodeNumber'),
                        'title': item.get('title'),
                        'release_date': item.get('airDate')[:10] if item.get('airDate') else None,
                        'youtube_url': item.get('youtubeUrl'),
                        'guests': guests,
                        'regulars': regulars,
                        'description': item.get('description')
                    })
                
                page += 1
                time.sleep(0.5) # Be nice to the API
            else:
                print(f"  Error: Received status code {response.status_code} on page {page}")
                break
                
        except Exception as e:
            print(f"  Error scraping killtonydb.com on page {page}: {e}")
            break
    
    print(f"\n  Found {len(episodes)} episodes from killtonydb.com")
    return episodes


def merge_episodes(primary_episodes, secondary_episodes):
    """Merge episode lists, prioritizing primary source and deduplicating."""
    merged = []
    seen_numbers = set()
    
    # Process primary source first
    for ep in primary_episodes:
        ep_num = ep.get('episode_number')
        if ep_num is not None and ep_num not in seen_numbers:
            merged.append(ep)
            seen_numbers.add(ep_num)
            
    # Process secondary source
    for ep in secondary_episodes:
        ep_num = ep.get('episode_number')
        if ep_num is not None and ep_num not in seen_numbers:
            merged.append(ep)
            seen_numbers.add(ep_num)
            
    # Sort by episode number descending
    merged.sort(key=lambda x: x.get('episode_number') or 0, reverse=True)
    return merged

def run_scraper():
    """Main scraper function"""
    print("Kill Tony Episode Scraper")
    print("=" * 50)
    print()

    # 1. Scrape from killtonydb.com (Robust Source)
    kt_episodes = scrape_killtonydb()

    # 2. Scrape from YouTube (Optional/Fallback)
    yt_episodes = []
    
    # Check environment variable first
    api_key = os.environ.get('YOUTUBE_API_KEY')
    
    if not api_key:
        api_key = input("\nEnter YouTube API key to also scrape YouTube (or press Enter to skip): ").strip()
    else:
        print("\nUsing YouTube API key from environment variable.")

    if api_key:
        print("Scraping YouTube channel...")
        yt_episodes = scrape_youtube_channel(api_key)
    
    # Merge and Deduplicate
    all_episodes = merge_episodes(kt_episodes, yt_episodes)
    
    if yt_episodes:
        print(f"  Merged YouTube data. Total unique episodes: {len(all_episodes)}")

    print()
    print(f"Total episodes collected: {len(all_episodes)}")

    if all_episodes:
        export_to_csv(all_episodes)
    else:
        print("\nNo episodes scraped.")

# ============================================
# MAIN ENTRY POINT
# ============================================

def main():
    if len(sys.argv) < 2:
        print("Usage:")
        print("  python kill_tony_toolkit.py load     # Load data into database")
        print("  python kill_tony_toolkit.py scrape   # Scrape episode data")
        print("  python kill_tony_toolkit.py ratetony-scrape  # Scrape RateTony episode metadata")
        print("Options:")
        print(f"  --sqlite [path]    Use SQLite (default: {SQLITE_DB_FILE})")
        print("  --postgres         Use PostgreSQL")
        print("  --episodes [path]  Path to custom episodes CSV for loading")
        sys.exit(1)

    command = sys.argv[1].lower()
    
    # Default to SQLite
    sqlite_file = SQLITE_DB_FILE
    episodes_csv = None
    
    if '--postgres' in sys.argv:
        sqlite_file = None
    elif '--sqlite' in sys.argv:
        idx = sys.argv.index('--sqlite')
        if idx + 1 < len(sys.argv) and not sys.argv[idx + 1].startswith('--'):
            sqlite_file = sys.argv[idx + 1]

    if '--episodes' in sys.argv:
        idx = sys.argv.index('--episodes')
        if idx + 1 < len(sys.argv) and not sys.argv[idx + 1].startswith('--'):
            episodes_csv = sys.argv[idx + 1]

    if command == 'load':
        run_loader(sqlite_file, episodes_csv)
    elif command == 'scrape':
        run_scraper()
    elif command == 'ratetony-scrape':
        from ratetony_scraper import scrape_ratetony_episodes, export_rows
        episodes = scrape_ratetony_episodes()
        export_rows(episodes, 'ratetony_episodes.csv', [
            'ratetony_episode_id', 'slug', 'canonical_url', 'sitemap_lastmod',
            'episode_number', 'title', 'description', 'youtube_url', 'scraped_at'
        ])
        print(f"✓ Episodes: {len(episodes)}")
    else:
        print(f"Unknown command: {command}")
        print("Valid commands: load, scrape, ratetony-scrape")
        sys.exit(1)

if __name__ == '__main__':
    main()
