-- ============================================
-- KILL TONY DATABASE - COMPLETE SQL SETUP
-- ============================================
-- This file contains:
-- 1. Full database schema (18 tables)
-- 2. Example queries (12 queries)
-- ============================================

-- ============================================
-- PART 1: DATABASE SCHEMA
-- ============================================

-- LOCATIONS AND VENUES
CREATE TABLE Locations (
    location_id SERIAL PRIMARY KEY,
    city VARCHAR(100) NOT NULL,
    state_region VARCHAR(100),
    country VARCHAR(100) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE Venues (
    venue_id SERIAL PRIMARY KEY,
    venue_name VARCHAR(200) NOT NULL,
    location_id INTEGER REFERENCES Locations(location_id),
    address VARCHAR(300),
    seating_capacity INTEGER,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- EPISODES
CREATE TABLE Episodes (
    episode_id SERIAL PRIMARY KEY,
    episode_number INTEGER UNIQUE NOT NULL,
    title VARCHAR(300),
    record_date DATE,
    release_date DATE,
    location_id INTEGER REFERENCES Locations(location_id),
    venue_id INTEGER REFERENCES Venues(venue_id),
    youtube_url VARCHAR(500),
    audio_url VARCHAR(500),
    duration_seconds INTEGER,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_episode_number ON Episodes(episode_number);
CREATE INDEX idx_release_date ON Episodes(release_date);

-- PEOPLE
CREATE TABLE Persons (
    person_id SERIAL PRIMARY KEY,
    full_name VARCHAR(200) NOT NULL UNIQUE,
    stage_name VARCHAR(200),
    is_active BOOLEAN DEFAULT TRUE,
    primary_role VARCHAR(50) CHECK (primary_role IN ('host', 'producer', 'band', 'regular', 'guest', 'comedian', 'other')),
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_person_name ON Persons(full_name);
CREATE INDEX idx_stage_name ON Persons(stage_name);

-- PERSON BADGES
CREATE TABLE PersonBadges (
    badge_id SERIAL PRIMARY KEY,
    badge_name VARCHAR(100) NOT NULL UNIQUE,
    badge_description TEXT
);

CREATE TABLE PersonBadgesMap (
    person_badge_map_id SERIAL PRIMARY KEY,
    person_id INTEGER REFERENCES Persons(person_id) ON DELETE CASCADE,
    badge_id INTEGER REFERENCES PersonBadges(badge_id) ON DELETE CASCADE,
    start_date DATE,
    end_date DATE,
    UNIQUE(person_id, badge_id, start_date)
);

-- EPISODE ROLES AND PARTICIPANTS
CREATE TABLE EpisodeRoles (
    episode_role_id SERIAL PRIMARY KEY,
    role_name VARCHAR(100) NOT NULL UNIQUE,
    role_description TEXT
);

CREATE TABLE EpisodeParticipants (
    episode_participant_id SERIAL PRIMARY KEY,
    episode_id INTEGER REFERENCES Episodes(episode_id) ON DELETE CASCADE,
    person_id INTEGER REFERENCES Persons(person_id) ON DELETE CASCADE,
    episode_role_id INTEGER REFERENCES EpisodeRoles(episode_role_id),
    billing_order INTEGER,
    is_panel BOOLEAN DEFAULT FALSE,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(episode_id, person_id)
);

CREATE INDEX idx_episode_participants ON EpisodeParticipants(episode_id, person_id);

-- PERFORMANCES
CREATE TABLE Performances (
    performance_id SERIAL PRIMARY KEY,
    episode_id INTEGER REFERENCES Episodes(episode_id) ON DELETE CASCADE,
    person_id INTEGER REFERENCES Persons(person_id) ON DELETE CASCADE,
    performance_order INTEGER,
    is_bucket_pull BOOLEAN DEFAULT FALSE,
    is_regular_set BOOLEAN DEFAULT FALSE,
    is_golden_ticket_use BOOLEAN DEFAULT FALSE,
    timecode_start INTEGER,
    timecode_end INTEGER,
    set_length_seconds INTEGER,
    result_tag VARCHAR(50) CHECK (result_tag IN ('killed', 'bombed', 'mixed', 'unknown')),
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_performance_episode ON Performances(episode_id);
CREATE INDEX idx_performance_person ON Performances(person_id);

-- SPECIAL EVENTS
CREATE TABLE SpecialEventTypes (
    special_event_type_id SERIAL PRIMARY KEY,
    name VARCHAR(200) NOT NULL UNIQUE,
    description TEXT
);

CREATE TABLE SpecialEvents (
    special_event_id SERIAL PRIMARY KEY,
    episode_id INTEGER REFERENCES Episodes(episode_id) ON DELETE CASCADE,
    performance_id INTEGER REFERENCES Performances(performance_id) ON DELETE SET NULL,
    person_id INTEGER REFERENCES Persons(person_id) ON DELETE SET NULL,
    special_event_type_id INTEGER REFERENCES SpecialEventTypes(special_event_type_id),
    timecode INTEGER,
    description TEXT,
    severity_or_hype_rating INTEGER CHECK (severity_or_hype_rating BETWEEN 1 AND 5),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(episode_id, person_id, special_event_type_id, timecode)
);

CREATE INDEX idx_special_events_episode ON SpecialEvents(episode_id);
CREATE INDEX idx_special_events_type ON SpecialEvents(special_event_type_id);

-- TAGS AND SPONSORS
CREATE TABLE EpisodeTags (
    tag_id SERIAL PRIMARY KEY,
    tag_name VARCHAR(100) NOT NULL UNIQUE
);

CREATE TABLE EpisodeTagsMap (
    episode_id INTEGER REFERENCES Episodes(episode_id) ON DELETE CASCADE,
    tag_id INTEGER REFERENCES EpisodeTags(tag_id) ON DELETE CASCADE,
    PRIMARY KEY (episode_id, tag_id)
);

CREATE TABLE Sponsors (
    sponsor_id SERIAL PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    url VARCHAR(500)
);

CREATE TABLE EpisodeSponsors (
    episode_sponsor_id SERIAL PRIMARY KEY,
    episode_id INTEGER REFERENCES Episodes(episode_id) ON DELETE CASCADE,
    sponsor_id INTEGER REFERENCES Sponsors(sponsor_id) ON DELETE CASCADE,
    ad_read_position VARCHAR(50)
);

-- RATETONY SOURCE MAP (EPISODE METADATA ONLY)
CREATE TABLE RateTonyEpisodeMap (
    ratetony_episode_id VARCHAR(64) PRIMARY KEY,
    episode_id INTEGER REFERENCES Episodes(episode_id) ON DELETE SET NULL,
    slug VARCHAR(300) NOT NULL,
    canonical_url VARCHAR(500) UNIQUE NOT NULL,
    sitemap_lastmod TIMESTAMP,
    title VARCHAR(300),
    description TEXT,
    youtube_url VARCHAR(500),
    scraped_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_ratetony_episode_number ON RateTonyEpisodeMap(episode_id);

-- SEED DATA
INSERT INTO PersonBadges (badge_name, badge_description) VALUES
    ('Host', 'Show host'),
    ('Producer', 'Show producer'),
    ('Band', 'Band member'),
    ('Regular', 'Regular performer'),
    ('Golden Ticket', 'Golden ticket winner'),
    ('Guest', 'Guest appearance');

INSERT INTO EpisodeRoles (role_name, role_description) VALUES
    ('Host', 'Main host of the episode'),
    ('Co-host', 'Co-hosting the episode'),
    ('Guest', 'Guest panelist'),
    ('Band', 'Band member'),
    ('Regular', 'Regular performer'),
    ('Golden Ticket', 'Golden ticket winner performing'),
    ('Bucket Comedian', 'Bucket pull comedian');

INSERT INTO SpecialEventTypes (name, description) VALUES
    ('Golden Ticket Awarded', 'A golden ticket was awarded to a comedian'),
    ('Walkout', 'Someone walked out during their set or interview'),
    ('Guest Meltdown', 'A guest had a meltdown or controversial moment'),
    ('First Appearance', 'First appearance of a notable person'),
    ('Tribute', 'Tribute to someone or something'),
    ('Holiday Special', 'Holiday-themed episode'),
    ('Arena Show', 'Large arena show'),
    ('Special Episode Format', 'Non-standard episode format'),
    ('Milestone Episode', 'Episode number milestone'),
    ('High Profile Guest', 'Very high profile or celebrity guest');

INSERT INTO EpisodeTags (tag_name) VALUES
    ('Best Of'),
    ('Road Show'),
    ('Arena Show'),
    ('Regulars Episode'),
    ('Controversy'),
    ('Viral Moment');


-- ============================================
-- PART 2: EXAMPLE QUERIES
-- ============================================

-- Query 1: Find all episodes with Joe Rogan as a guest
-- SELECT e.episode_number, e.title, e.release_date, v.venue_name, l.city
-- FROM Episodes e
-- JOIN EpisodeParticipants ep ON e.episode_id = ep.episode_id
-- JOIN Persons p ON ep.person_id = p.person_id
-- JOIN Venues v ON e.venue_id = v.venue_id
-- JOIN Locations l ON v.location_id = l.location_id
-- WHERE p.full_name = 'Joe Rogan'
-- AND ep.episode_role_id = (SELECT episode_role_id FROM EpisodeRoles WHERE role_name = 'Guest')
-- ORDER BY e.episode_number;

-- Query 2: List all golden ticket winners with episodes they won
-- SELECT p.full_name, p.stage_name, e.episode_number, e.title, e.release_date, se.timecode
-- FROM SpecialEvents se
-- JOIN Episodes e ON se.episode_id = e.episode_id
-- JOIN Persons p ON se.person_id = p.person_id
-- JOIN SpecialEventTypes set ON se.special_event_type_id = set.special_event_type_id
-- WHERE set.name = 'Golden Ticket Awarded'
-- ORDER BY e.episode_number;

-- Query 3: Get all performances by golden ticket winners
-- SELECT p.full_name, e.episode_number, e.release_date,
--        perf.is_golden_ticket_use, perf.is_bucket_pull,
--        perf.timecode_start, perf.result_tag
-- FROM Performances perf
-- JOIN Persons p ON perf.person_id = p.person_id
-- JOIN Episodes e ON perf.episode_id = e.episode_id
-- JOIN PersonBadgesMap pbm ON p.person_id = pbm.person_id
-- JOIN PersonBadges pb ON pbm.badge_id = pb.badge_id
-- WHERE pb.badge_name = 'Golden Ticket'
-- ORDER BY e.episode_number;

-- Query 4: Find golden ticket awards in Austin
-- SELECT e.episode_number, e.title, e.release_date, l.city, v.venue_name,
--        p.full_name as winner_name, se.description
-- FROM SpecialEvents se
-- JOIN Episodes e ON se.episode_id = e.episode_id
-- JOIN SpecialEventTypes set ON se.special_event_type_id = set.special_event_type_id
-- JOIN Persons p ON se.person_id = p.person_id
-- JOIN Venues v ON e.venue_id = v.venue_id
-- JOIN Locations l ON v.location_id = l.location_id
-- WHERE set.name = 'Golden Ticket Awarded' AND l.city = 'Austin'
-- ORDER BY e.release_date DESC;

-- Query 5: List all regulars and their statistics
-- SELECT p.full_name, p.stage_name,
--        COUNT(DISTINCT ep.episode_id) as total_appearances,
--        MIN(e.release_date) as first_appearance,
--        MAX(e.release_date) as last_appearance
-- FROM Persons p
-- JOIN PersonBadgesMap pbm ON p.person_id = pbm.person_id
-- JOIN PersonBadges pb ON pbm.badge_id = pb.badge_id
-- JOIN EpisodeParticipants ep ON p.person_id = ep.person_id
-- JOIN Episodes e ON ep.episode_id = e.episode_id
-- WHERE pb.badge_name = 'Regular'
-- GROUP BY p.person_id, p.full_name, p.stage_name
-- ORDER BY total_appearances DESC;

-- Query 6: Most frequent guests (top 10)
-- SELECT p.full_name, p.stage_name,
--        COUNT(DISTINCT ep.episode_id) as guest_appearances
-- FROM Persons p
-- JOIN EpisodeParticipants ep ON p.person_id = ep.person_id
-- JOIN EpisodeRoles er ON ep.episode_role_id = er.episode_role_id
-- WHERE er.role_name = 'Guest'
-- GROUP BY p.person_id, p.full_name, p.stage_name
-- ORDER BY guest_appearances DESC
-- LIMIT 10;

-- Query 7: Episode summary with all participants
-- SELECT e.episode_number, e.title, e.release_date, v.venue_name,
--        l.city || ', ' || l.state_region as location,
--        STRING_AGG(DISTINCT CASE WHEN er.role_name = 'Guest' THEN p.stage_name END, ', ') as guests,
--        STRING_AGG(DISTINCT CASE WHEN er.role_name = 'Regular' THEN p.stage_name END, ', ') as regulars
-- FROM Episodes e
-- LEFT JOIN Venues v ON e.venue_id = v.venue_id
-- LEFT JOIN Locations l ON v.location_id = l.location_id
-- LEFT JOIN EpisodeParticipants ep ON e.episode_id = ep.episode_id
-- LEFT JOIN Persons p ON ep.person_id = p.person_id
-- LEFT JOIN EpisodeRoles er ON ep.episode_role_id = er.episode_role_id
-- WHERE e.episode_number >= 700
-- GROUP BY e.episode_id, e.episode_number, e.title, e.release_date, v.venue_name, l.city, l.state_region
-- ORDER BY e.episode_number DESC;

-- Query 8: Special events listing
-- SELECT e.episode_number, e.title, e.release_date, set.name as event_type,
--        se.description, p.full_name as involved_person
-- FROM SpecialEvents se
-- JOIN Episodes e ON se.episode_id = e.episode_id
-- JOIN SpecialEventTypes set ON se.special_event_type_id = set.special_event_type_id
-- LEFT JOIN Persons p ON se.person_id = p.person_id
-- ORDER BY e.episode_number DESC;

-- Query 9: Venue history
-- SELECT v.venue_name, l.city, l.state_region,
--        COUNT(e.episode_id) as total_episodes,
--        MIN(e.release_date) as first_episode,
--        MAX(e.release_date) as last_episode
-- FROM Venues v
-- JOIN Locations l ON v.location_id = l.location_id
-- LEFT JOIN Episodes e ON v.venue_id = e.venue_id
-- GROUP BY v.venue_id, v.venue_name, l.city, l.state_region
-- ORDER BY first_episode;

-- Query 10: Recent episodes (last 10)
-- SELECT e.episode_number, e.title, e.release_date, v.venue_name, l.city,
--        (SELECT STRING_AGG(p2.stage_name, ', ')
--         FROM EpisodeParticipants ep2
--         JOIN Persons p2 ON ep2.person_id = p2.person_id
--         JOIN EpisodeRoles er2 ON ep2.episode_role_id = er2.episode_role_id
--         WHERE ep2.episode_id = e.episode_id AND er2.role_name = 'Guest') as guests
-- FROM Episodes e
-- LEFT JOIN Venues v ON e.venue_id = v.venue_id
-- LEFT JOIN Locations l ON v.location_id = l.location_id
-- ORDER BY e.release_date DESC
-- LIMIT 10;

-- Query 11: Band member appearances
-- SELECT p.full_name, p.stage_name,
--        COUNT(DISTINCT ep.episode_id) as episodes_played,
--        MIN(e.release_date) as first_show,
--        MAX(e.release_date) as most_recent_show
-- FROM Persons p
-- JOIN PersonBadgesMap pbm ON p.person_id = pbm.person_id
-- JOIN PersonBadges pb ON pbm.badge_id = pb.badge_id
-- JOIN EpisodeParticipants ep ON p.person_id = ep.person_id
-- JOIN Episodes e ON ep.episode_id = e.episode_id
-- WHERE pb.badge_name = 'Band'
-- GROUP BY p.person_id, p.full_name, p.stage_name
-- ORDER BY episodes_played DESC;

-- Query 12: Timeline of venue changes
-- SELECT v.venue_name, l.city,
--        COUNT(e.episode_id) as episodes,
--        MIN(e.episode_number) as first_ep_number,
--        MAX(e.episode_number) as last_ep_number,
--        MIN(e.release_date) as period_start,
--        MAX(e.release_date) as period_end
-- FROM Episodes e
-- JOIN Venues v ON e.venue_id = v.venue_id
-- JOIN Locations l ON v.location_id = l.location_id
-- GROUP BY v.venue_id, v.venue_name, l.city
-- ORDER BY MIN(e.release_date);

-- ============================================
-- END OF COMBINED SQL FILE
-- ============================================
