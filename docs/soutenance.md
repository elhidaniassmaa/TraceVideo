# TraceVideo — dossier de soutenance

## But

Déterminer si une vidéo « suspecte » provient d'une source connue de
l'archive, puis lister les incohérences (image, son, texte, contexte) afin
d'aider une revue humaine, sans jamais conclure à la place de l'humain.

## Architecture

- `src/tracevideo` : ingestion (`ingest.py`), prétraitement
  (`preprocess.py`, `media.py`), descripteurs (`visual.py`, `audio.py`,
  `clip.py`), indexation (`index.py`), recherche (`search.py`,
  `align.py`), vérification (`verify.py`, `orbcheck.py`), fiche de preuves
  (`report.py`), API FastAPI (`api.py`).
- `src/tracevideo/sql/001..004` : schéma idempotent (voir `docs/schema.md`)
  avec `anomalies`, `processing_jobs`, `quality_checks` et cinq vues de
  statistiques.
- `frontend/` : React + Vite ; pages Vérifier / Bibliothèque / Tableau de
  bord ; verdict coloré, deux lecteurs synchronisés sur le passage retrouvé,
  cartes avant/après, import SRT, mascotte SVG animée, `prefers-reduced-motion`.
- PostgreSQL 16 + pgvector dans Docker (port hôte 5434).
- IA optionnelle (`uv sync --extra ai`) : faster-whisper (transcription),
  sentence-transformers (CLIP, similarité sémantique).

## Schéma de la base (résumé)

`sources → videos ↔ media_files`, `videos → frames → image_features`,
`videos → audio_segments / audio_fingerprints / subtitles`,
`queries → anomalies / reviews`, plus `processing_jobs`, `quality_checks`,
`ingestion_runs → rejected_files`. Diagramme complet dans `docs/schema.md`.

## Scénario de démonstration (5 minutes)

1. `docker compose up -d --wait`, `uv run uvicorn tracevideo.api:app`,
   puis `npm run dev` dans `frontend/` : ouvrir http://127.0.0.1:5173.
2. Page **Vérifier** : glisser `data/requetes/copie_extait.mp4`, légende
   vide, « Analyser ». Mascotte animée, étapes images/son/texte/comparaison,
   puis verdict vert « correspond à une source, sans incohérence ».
3. Cliquer « ▶ Lire les deux » : suspect et référence démarrent ensemble au
   passage retrouvé ; jauges Image et Son, frise du passage.
4. Refaire l'analyse avec `copie_extait.mp4` et le SRT
   `srt_nombre.srt` : verdict rouge, carte avant/après « numeric ».
5. Analyser `inconnue_1.mp4` : verdict orange « aucune source fiable », les
   candidats apparaissent en « pistes explorées », pas comme des résultats.
6. Page **Tableau de bord** : volumes, états, anomalies par type, traitements
   et contrôles qualité (vues SQL). Page **Bibliothèque** : durées réelles.

## Démonstration complémentaire : vidéo parlée synthétique « voix1 »

`data/metadata/videos/voix1.mp4` est une vidéo de test synthétique (voix
artificielle) référencée dans l'archive ; sa transcription Whisper (VAD actif)
conserve « Today in Rabat, 20 people are present. / The road is not
closed. ». Trois analyses via l'API (`POST /api/analyses` puis consultation
du rapport) donnent :

| Analyse (SRT fourni) | Attendu | Obtenu |
|---|---|---|
| SRT original | retrouvée, aucune incohérence | retrouvée, aucune anomalie |
| « 200 people » au lieu de « 20 » | alerte `numeric` | retrouvée + anomalie `numeric` |
| « The road is closed » au lieu de « is not closed » | alerte `negation` | retrouvée + anomalie `negation` |



Fichier source des cas : `data/requetes/cas.csv` ; résultats bruts dans
`data/requetes/resultats_cas.csv`.

| Cas | Attendu | Obtenu | Verdict |
|---|---|---|---|
| copie_extait.mp4 | retrouvée, sans anomalie | retrouvée, aucune anomalie | OK |
| copie_compressee.mp4 | retrouvée, sans anomalie | retrouvée, aucune anomalie | OK |
| copie_recadree.mp4 | retrouvée, sans anomalie | retrouvée, aucune anomalie | OK |
| copie_son_remplace.mp4 | retrouvée (son pouvant alerter) | retrouvée, aucune anomalie | OK |
| extrait + SRT nombre changé | anomalie `numeric` | retrouvée, aucune anomalie (aucune parole fiable retenue côté référence) | ÉCHEC |
| extrait + SRT négation | anomalie `negation` | retrouvée, aucune anomalie (idem) | ÉCHEC |
| inconnue_1/2/3.mp4 | non retrouvée | non retrouvée | OK ×3 |
| WhatsApp plage (avant ingestion) | non retrouvée | retrouvée (référence ajoutée entre-temps : cas caduc) | ÉCHEC documenté |
| lieu changé | anomalie `location` | NON TESTABLE (aucune métadonnée lieu vérifiée) |
| date changée | anomalie `chronology` | NON TESTABLE (aucune date d'événement vérifiée) |

Bilan de la passe finale (après activation du VAD et du filtre de
fiabilité) : 12 cas, 7 OK, 3 échecs documentés, 2 non testables. Les
fausses alertes `numeric` sur ambiance ont disparu ; les deux cas SRT
échouent désormais parce qu'aucune vidéo référence ne conserve de
parole jugée fiable, donc aucun texte de référence n'existe pour la
comparaison (un SRT fourni reste comparé dès qu'une référence parle
réellement).

Après réparation de la transcription (audio chargé via librosa pour
contourner un décodeur `av` incompatible), la relance des cas concernés
donne bien `numeric` et `negation` ; les deux anomalies sont aussi
persistées en base (table `anomalies`). Aucun seuil ni attendu n'a été
modifié pour faire passer un cas.

Chiffres de la base à ce jour : 16 vidéos références (10 Wikimedia
« flood/storm », 3 sources initiales, 1 vidéo WhatsApp personnelle, la
vidéo de test synthétique voix1 et sa copie de référence), 265 images
indexées, 18 051 empreintes audio, 4 segments Whisper conservés (voix1 :
2 par copie), 60 analyses, 15 anomalies persistées, 47 traitements
tracés, 29 contrôles qualité.

## Limites honnêtes

- Corpus réel : 10 vidéos Wikimedia (flood/storm) + 3 sources initiales +
  vidéo WhatsApp personnelle ; les requêtes « waves/wildfire/news speech »
  ont échoué (recherche Commons saturée puis disque plein), sans invention
  de substituts.
- Métadonnées Wikimedia : lieu et date d'événement absents ; cas lieu/date
  donc non testables, affichés comme tels.
- Transcriptions : VAD actif et segments peu fiables ignorés
  (`no_speech_prob` > 0,6 ou `avg_logprob` < -1) ; sur ce corpus
  d'ambiance, aucun segment n'est retenu, donc les alertes texte ne
  peuvent pas être déclenchées ; un SRT fourni reste comparé dès qu'une
  référence parle réellement.
- CLIP : indexation possible mais non exécutée sur le corpus complet ;
  seuil 0,92 non recalibré.
- L'anomalie audio n'est émise que si la référence possède des empreintes
  audio ; le cas « son remplacé » peut donc rester silencieux.
- Durées : corrigées par décodage ffmpeg (conteneurs webm mensongers).

## 15 questions probables et réponses simples

1. **Comment savez-vous que la vidéo est retrouvée ?** Les images d'une
   requête sont comparées par cosinus aux descripteurs (HSV/LBP/HOG) et le
   son par empreintes ; un candidat est retenu au-delà des seuils 0,80/0,05.
2. **Pourquoi deux lecteurs ?** Pour confronter visuellement le suspect et
   le passage correspondant de la source, démarrés au même instant.
3. **Que signifie une anomalie « numeric » ?** Un nombre ou une date cité
   diffère entre la référence et le suspect.
4. **Et « negation » ?** Une négation apparaît ou disparaît (« pas », « ne
   … jamais », anglais et arabe inclus).
5. **Le système remplace-t-il l'humain ?** Non : chaque anomalie porte le
   statut « à vérifier » et une revue humaine est enregistrée.
6. **Pourquoi certaines durées étaient fausses ?** Des conteneurs webm
   annonçaient 9 104 s ; nous mesurons la durée réellement décodable.
7. **Comment éviter les doublons ?** Empreinte SHA-256 du fichier, colonne
   unique en base ; l'ingestion les compte comme doublons.
8. **Les métadonnées sont-elles fiables ?** Elles portent un statut
   (verified/declared/unknown) ; les alertes le rappellent.
9. **Whisper sert à quoi ?** À transcrire requête et référence pour
   comparer le texte ; le résultat peut être vide ou douteux.
10. **CLIP est-il utilisé ?** Optionnel : `--method clip` et indexation
    `python -m tracevideo.clip` ; non calibré sur notre corpus.
11. **Comment les statistiques sont-elles produites ?** Cinq vues SQL
    (`stats_*`) exposées par `/api/stats` et `/api/stats/details`.
12. **Que trace `processing_jobs` ?** Chaque ingestion et indexation,
    acceptée, doublon, rejet, réussie ou échouée, avec horodatage.
13. **Et `quality_checks` ?** Durées mesurées/corrigées et présence audio
    par vidéo, pour auditabilité.
14. **Peut-on rejouer les cas ?** Oui : `build_cases.py` puis
    `run_cases.py` écrivent `resultats_cas.csv` (attendu/obtenu/verdict).
15. **Risque juridique des sources ?** Seules des vidéos sous licence libre
    (CC0/CC BY/CC BY-SA/domaine public) sont archivées, avec lien source ;
    la vidéo WhatsApp est déclarée source personnelle sans lieu ni date.
