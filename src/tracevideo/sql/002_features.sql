-- Phases 3 à 6 : données dérivées et vecteurs. Script idempotent.
CREATE TABLE IF NOT EXISTS frames (
    id serial PRIMARY KEY,
    video_id int NOT NULL REFERENCES videos(id) ON DELETE CASCADE,
    t_ms int NOT NULL,
    path text NOT NULL
);
CREATE TABLE IF NOT EXISTS image_features (
    frame_id int NOT NULL REFERENCES frames(id) ON DELETE CASCADE,
    kind text NOT NULL,
    version text NOT NULL,
    vec vector NOT NULL,
    PRIMARY KEY (frame_id, kind, version)
);
CREATE TABLE IF NOT EXISTS audio_segments (
    id serial PRIMARY KEY,
    video_id int NOT NULL REFERENCES videos(id) ON DELETE CASCADE,
    start_ms int NOT NULL,
    version text NOT NULL,
    mfcc vector(40) NOT NULL
);
CREATE TABLE IF NOT EXISTS audio_fingerprints (
    hash bigint NOT NULL,
    video_id int NOT NULL REFERENCES videos(id) ON DELETE CASCADE,
    t_ms int NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_fingerprints_hash ON audio_fingerprints(hash);
CREATE TABLE IF NOT EXISTS subtitles (
    id serial PRIMARY KEY,
    video_id int NOT NULL REFERENCES videos(id) ON DELETE CASCADE,
    start_ms int NOT NULL,
    end_ms int NOT NULL,
    text text NOT NULL,
    origin text NOT NULL
);
