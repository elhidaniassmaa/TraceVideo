# Schéma de la base TraceVideo

Les scripts `src/tracevideo/sql/001..004` sont idempotents et appliqués dans
l'ordre par `tracevideo.db.migrate()`.

```mermaid
erDiagram
    sources ||--o{ videos : "source_id"
    videos ||--|| media_files : "video_id"
    videos ||--o{ frames : "id"
    frames ||--o{ image_features : "frame_id"
    videos ||--o{ audio_segments : "id"
    videos ||--o{ audio_fingerprints : "id"
    videos ||--o{ subtitles : "id"
    videos ||--o{ processing_jobs : "id"
    videos ||--o{ quality_checks : "id"
    queries ||--o{ anomalies : "id"
    queries ||--o{ reviews : "id"
    ingestion_runs ||--o{ rejected_files : "run_id"

    sources { int id PK text name }
    videos { int id PK int source_id FK text title text license text location date event_date text processing_status }
    media_files { int video_id PK text path char file_hash bigint file_size int duration_ms int width int height bool has_audio }
    frames { int id PK int video_id FK int t_ms text path }
    image_features { int frame_id PK text kind text version vector vec }
    audio_segments { int id PK int video_id FK int start_ms text version vector mfcc }
    audio_fingerprints { bigint hash int video_id FK int t_ms }
    subtitles { int id PK int video_id FK int start_ms int end_ms text text text origin }
    queries { int id PK text filename text caption text status jsonb report }
    anomalies { int id PK int query_id FK text type int position_ms text original text suspect double score text justification }
    reviews { int id PK int query_id FK text decision text comment }
    processing_jobs { int id PK int video_id FK text kind text status text detail }
    quality_checks { int id PK int video_id FK text scope text name text result double value }
    ingestion_runs { int id PK int accepted int duplicates int rejected }
    rejected_files { int id PK int run_id FK text path text stage text reason }
```

## Rôles

- `media_files` : une ligne par vidéo de référence (chemin, empreinte SHA-256,
  durée réelle mesurée par ffprobe, présence de piste audio).
- `image_features` / `audio_segments` / `audio_fingerprints` / `subtitles` :
  index multimodal (HSV, LBP, HOG, pHash, CLIP ; MFCC ; empreintes ;
  sous-titres d'origine `file`, `whisper` ou `ocr`).
- `queries` et `anomalies`, `reviews` : cycle d'analyse et revue humaine ;
  chaque incohérence détectée est persistée avec sa justification.
- `processing_jobs` : une ligne par traitement réel (ingestion acceptée,
  doublon, rejet, indexation réussie ou échouée), horodatée.
- `quality_checks` : contrôles mesurés (durée en secondes, présence audio,
  correction de durée) pour auditabilité.

## Vues de statistiques

- `stats_overview` : volumes généraux (vidéos, images, segments audio, octets,
  analyses) — consommée par `GET /api/stats`.
- `stats_processing` : vidéos par état de traitement.
- `stats_anomalies` : incohérences détectées par type.
- `stats_jobs` : traitements par genre et statut.
- `stats_quality` : contrôles qualité par nom et résultat.

`GET /api/stats/details` expose ces quatre vues pour le tableau de bord.
