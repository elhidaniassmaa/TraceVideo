# TraceVideo

Vérification de vidéos : retrouver la source d'un fichier suspect dans une
archive de vidéos sous licence libre, puis signaler les incohérences
(images, son, texte, contexte) pour une revue humaine.

## Prérequis

- Python 3.12+, [uv](https://docs.astral.sh/uv/), Docker Desktop, Node.js 18+,
  ffmpeg/ffprobe et (facultatif) tesseract pour l'OCR.
- Environ 4 Go d'espace disque libre pour la base, l'index et le modèle Whisper.

## Installation depuis zéro

```powershell
git clone <depot> TraceVideo
cd TraceVideo
Copy-Item .env.example .env      # puis ajustez l'hôte/mot de passe si besoin
docker compose up -d --wait     # PostgreSQL + pgvector sur 127.0.0.1:5434
uv sync                          # dépendances de base
uv sync --extra ai               # facultatif : Whisper, CLIP (plus lourd)
uv run python scripts/init_data.py     # arborescence data/
uv run python -m tracevideo.db          # migrations 001 à 004 (idempotentes)
```

## Alimenter l'archive

```powershell
# Télécharger des vidéos libres (recherche Commons, filtre licence/taille).
uv run python scripts/collect_wikimedia.py flood --limit 6 --max-mb 30
uv run python scripts/merge_wikimedia.py      # fusion sans doublons
#   -> data/metadata/manifest_wm.csv (licence et lien conservés)
uv run python scripts/add_reference.py fichier.mp4 "Titre" source "licence"   # vidéo perso
uv run python -m tracevideo.ingest data/metadata/manifest_wm.csv
uv run python -m tracevideo.index             # images, descripteurs, audio
uv run python scripts/export_transcripts.py   # Whisper (VAD + filtre) -> subtitles + .srt
uv run python scripts/fix_durations.py         # durées réelles (décodage ffmpeg)
```

## Lancer l'application

```powershell
uv run uvicorn tracevideo.api:app --port 8000   # API sur http://127.0.0.1:8000
cd frontend; npm install; npm run dev            # interface sur http://127.0.0.1:5173
```

Pages : Vérifier (dépôt du fichier, verdict, deux lecteurs synchronisés,
incohérences avant/après, import SRT), Bibliothèque, Tableau de bord
(statistiques issues des vues SQL).

## Tests

```powershell
$env:POSTGRES_DB='tracevideo_test'
uv run python -c "from tracevideo.db import migrate; migrate()"
uv run python -m pytest -q          # base tracevideo_test
uv run ruff check .
cd frontend; npm run build
```

Cas de démonstration reproductibles :

```powershell
uv run python scripts/build_cases.py   # data/requetes + cas.csv
uv run python scripts/run_cases.py     # tableau attendu/obtenu + resultats_cas.csv
```

## Documentation

- `docs/schema.md` : schéma de la base et vues de statistiques.
- `docs/soutenance.md` : but, architecture, démonstration, résultats réels, limites.
- Sauvegardes pg_dump dans `outputs/` (hors Git).
