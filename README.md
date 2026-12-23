# TraceVideo
Multimodal reverse video search and content verification platform.

## Prérequis
Python 3.12, uv, Docker, FFmpeg, Node 22. Pour l'option `--ocr` : Tesseract (fra, eng).

## Lancer
```bash
uv sync
cp .env.example .env              # puis changer le mot de passe
docker compose up -d --wait
uv run python -m tracevideo.db    # crée les tables
uv run python -m tracevideo.ingest data/metadata/manifest.csv
uv run python -m tracevideo.index            # ajouter --ocr si besoin
uv run python -m tracevideo.search chemin/requete.mp4
uv run uvicorn tracevideo.api:app --reload
# dans un second terminal
cd frontend && npm ci && npm run dev
```
Le manifeste suit le format de `data_manifest.example.csv`.

## Tester et évaluer
```bash
uv run ruff check . && uv run ruff format --check .
uv run python -m pytest        # PostgreSQL doit être démarré
uv run python -m tracevideo.evaluate --unknown dossier_videos_inconnues
```
Les tests d'intégration écrivent dans la base configurée dans `.env`.

## Ce qui reste à faire
| Tâche | Personne |
|---|---|
| CLIP ou SSCD, comparaison avec CFT | 1 |
| Brancher la vérification ORB (`orb_inliers`) dans la recherche | 1 |
| Détection de scènes, filtre de flou (`blur_score`), HNSW | 1 |
| Migrations versionnées, table `processing_jobs`, contrôle de taille avant lecture | 1 |
| Brancher Whisper (`transcribe`) et la similarité sémantique, ajouter le NLI | 2 |
| Remplacer la liste de lieux par un modèle NER | 2 |
| Lecteur synchronisé, timeline, comparaison côte à côte | 2 |
| Calibrer les seuils de `search.py` sur le corpus réel | 2 |

L'API n'a pas d'authentification : la garder en local.
