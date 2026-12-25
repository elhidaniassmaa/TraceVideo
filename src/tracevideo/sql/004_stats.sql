-- Phase 10 : traçabilité des traitements et statistiques. Script idempotent.
CREATE TABLE IF NOT EXISTS anomalies (
    id serial PRIMARY KEY,
    query_id int NOT NULL REFERENCES queries(id) ON DELETE CASCADE,
    type text NOT NULL,
    position_ms int NOT NULL DEFAULT 0,
    original text,
    suspect text,
    score double precision,
    justification text,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_anomalies_query ON anomalies(query_id);
CREATE INDEX IF NOT EXISTS idx_anomalies_type ON anomalies(type);

CREATE TABLE IF NOT EXISTS processing_jobs (
    id serial PRIMARY KEY,
    video_id int REFERENCES videos(id) ON DELETE CASCADE,
    kind text NOT NULL,
    status text NOT NULL,
    detail text,
    started_at timestamptz NOT NULL DEFAULT now(),
    finished_at timestamptz
);
CREATE INDEX IF NOT EXISTS idx_jobs_kind ON processing_jobs(kind, status);

CREATE TABLE IF NOT EXISTS quality_checks (
    id serial PRIMARY KEY,
    video_id int REFERENCES videos(id) ON DELETE CASCADE,
    scope text NOT NULL,
    name text NOT NULL,
    result text NOT NULL,
    value double precision,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_checks_name ON quality_checks(name, result);

CREATE OR REPLACE VIEW stats_overview AS
SELECT (SELECT count(*) FROM videos) AS videos,
       (SELECT count(*) FROM frames) AS frames,
       (SELECT count(*) FROM audio_segments) AS audio_segments,
       (SELECT coalesce(sum(file_size), 0)::bigint FROM media_files) AS bytes,
       (SELECT count(*) FROM queries) AS analyses;

CREATE OR REPLACE VIEW stats_processing AS
SELECT processing_status AS label, count(*) AS total
FROM videos GROUP BY processing_status ORDER BY processing_status;

CREATE OR REPLACE VIEW stats_anomalies AS
SELECT type AS label, count(*) AS total
FROM anomalies GROUP BY type ORDER BY type;

CREATE OR REPLACE VIEW stats_jobs AS
SELECT kind, status, count(*) AS total
FROM processing_jobs GROUP BY kind, status ORDER BY kind, status;

CREATE OR REPLACE VIEW stats_quality AS
SELECT name, result, count(*) AS total
FROM quality_checks GROUP BY name, result ORDER BY name, result;
