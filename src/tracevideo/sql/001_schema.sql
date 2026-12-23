-- Phase 2 : sources, médias, traitements. Script idempotent.
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS sources (
    id serial PRIMARY KEY,
    name text UNIQUE NOT NULL
);
CREATE TABLE IF NOT EXISTS videos (
    id serial PRIMARY KEY,
    source_id int REFERENCES sources(id),
    title text NOT NULL,
    source_url text,
    license text,
    language text,
    location text,
    event_date date,
    publication_date date,
    metadata_status text NOT NULL DEFAULT 'unknown'
        CHECK (metadata_status IN ('verified', 'declared', 'unknown')),
    processing_status text NOT NULL DEFAULT 'ingested',
    ingested_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS media_files (
    video_id int PRIMARY KEY REFERENCES videos(id) ON DELETE CASCADE,
    path text NOT NULL,
    file_hash char(64) UNIQUE NOT NULL,
    file_size bigint NOT NULL,
    duration_ms int NOT NULL,
    width int NOT NULL,
    height int NOT NULL,
    has_audio boolean NOT NULL
);
CREATE TABLE IF NOT EXISTS ingestion_runs (
    id serial PRIMARY KEY,
    started_at timestamptz NOT NULL DEFAULT now(),
    accepted int NOT NULL DEFAULT 0,
    duplicates int NOT NULL DEFAULT 0,
    rejected int NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS rejected_files (
    id serial PRIMARY KEY,
    run_id int REFERENCES ingestion_runs(id),
    path text NOT NULL,
    stage text NOT NULL,
    reason text NOT NULL,
    rejected_at timestamptz NOT NULL DEFAULT now()
);
