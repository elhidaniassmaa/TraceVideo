# Diagnostiquer une erreur d'extraction

## Reproduire
```bash
ffprobe -v error -show_streams -show_format -of json data/raw/test.mp4
uv run python -m pytest tests/unit -v
```

| Erreur | Cause probable | Action |
|---|---|---|
| FileNotFoundError | ffprobe absent du PATH | Vérifier `ffprobe -version` |
| CalledProcessError | Fichier absent ou corrompu | Vérifier le chemin, relancer ffprobe |
| ValueError | Pas de flux vidéo, durée ou dimensions invalides | Lire la sortie JSON de ffprobe |
| TimeoutExpired | Analyse de plus de 20 s | Tester avec un extrait plus court |

À noter dans l'issue : commande, message complet, `ffmpeg -version`. Ne pas joindre la vidéo.