# Contrat de données des médias

Chaque ligne du manifeste représente un média.

| Champ | Type | Règle |
|---|---|---|
| file | string | Nom du fichier uniquement. Pas de chemin absolu dans un export partagé. |
| duration_ms | int | Durée en millisecondes, strictement positive. |
| width | int | Largeur entière positive du premier flux vidéo principal. |
| height | int | Hauteur entière positive du premier flux vidéo principal. |
| has_audio | bool | Sans audio, la vidéo est conservée pour la recherche visuelle et le parcours sonore est désactivé. |

## Règles de rejet
- Aucun flux vidéo principal (les images de couverture sont écartées).
- Durée absente ou inférieure ou égale à 0.
- Largeur ou hauteur inférieure ou égale à 0.
- Fichier illisible ou corrompu (ffprobe échoue).

## Exemple
```json
{"file": "sample.mp4", "duration_ms": 2000, "width": 160, "height": 120, "has_audio": true}
```

## Média de test
Un motif visuel (testsrc2) et une tonalité (sine) générés par ffmpeg. Aucune vidéo réelle n'est versionnée.
