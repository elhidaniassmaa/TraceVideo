-- Phases 7 à 9 : requêtes, anomalies et revue humaine.
CREATE TABLE IF NOT EXISTS queries (
    id serial PRIMARY KEY,
    filename text NOT NULL,
    caption text,
    status text NOT NULL DEFAULT 'pending',
    report jsonb,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS reviews (
    id serial PRIMARY KEY,
    query_id int NOT NULL REFERENCES queries(id) ON DELETE CASCADE,
    decision text NOT NULL CHECK (decision IN ('confirmed', 'rejected', 'uncertain')),
    comment text,
    created_at timestamptz NOT NULL DEFAULT now()
);
