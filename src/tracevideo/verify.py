"""Phase 8 : incohérences textuelles et contextuelles, avec justification."""

import datetime as dt
import difflib
import re
import unicodedata

NEGATIONS = {
    "ne", "pas", "jamais", "aucun", "aucune", "rien", "non",
    "not", "no", "never", "none", "لا", "لم", "لن", "ليس", "ما", "ماشي",
}  # fmt: skip
MONTHS = {
    "janvier": 1, "fevrier": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6,
    "juillet": 7, "aout": 8, "septembre": 9, "octobre": 10, "novembre": 11,
    "decembre": 12,
}  # fmt: skip
# Liste à compléter (ou remplacer par un modèle NER).
PLACES = [
    "casablanca", "rabat", "marrakech", "fes", "tanger", "agadir", "oujda",
    "tetouan", "meknes", "safi", "maroc", "valence", "espagne", "madrid",
    "paris", "france", "alger", "algerie", "tunis", "tunisie", "libye", "egypte",
]  # fmt: skip


# Anglais : mois, puis noms de lieux ramenés à leur forme française.
MONTHS.update({
    "january": 1, "february": 2, "april": 4, "june": 6, "july": 7,
    "august": 8, "september": 9, "october": 10, "november": 11, "december": 12,
})  # fmt: skip
# "may" et "march" sont aussi des verbes : acceptés seulement avant une date.
AMBIGUOUS = {"may": 5, "march": 3}
ALIASES = {
    "morocco": "maroc", "spain": "espagne", "valencia": "valence",
    "tangier": "tanger", "fez": "fes", "marrakesh": "marrakech",
    "algeria": "algerie", "algiers": "alger", "tunisia": "tunisie",
    "libya": "libye", "egypt": "egypte",
}  # fmt: skip


def normalize(text):
    text = unicodedata.normalize("NFKD", text.lower().replace("’", "'"))
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"\w+", lambda m: ALIASES.get(m[0], m[0]), text)


def numbers(text):
    joined = re.sub(r"(?<=\d)[\s\u00a0\u202f](?=\d{3}\b)", "", text)
    return sorted(n.replace(",", ".") for n in re.findall(r"\d+(?:[.,]\d+)?", joined))


def words(text):
    return re.findall(r"\w+", normalize(text).replace("n'", "ne "))


def negations(text):
    plain = {normalize(w) for w in NEGATIONS}
    return sum(w in plain for w in words(text))


def alert(kind, position, original, suspect, score, reason):
    return {
        "type": kind,
        "position_ms": position,
        "original": original,
        "suspect": suspect,
        "score": score,
        "justification": reason,
        "status": "to_verify",
    }


def compare_text(original, suspect, position=0):
    """Compare la phrase de référence et la phrase suspecte."""
    score = round(
        difflib.SequenceMatcher(None, words(original), words(suspect)).ratio(), 3
    )
    alerts = []
    args = (position, original, suspect, score)
    if numbers(original) != numbers(suspect):
        alerts.append(alert("numeric", *args, "Les nombres ou dates diffèrent."))
    if bool(negations(original)) != bool(negations(suspect)):
        alerts.append(alert("negation", *args, "Une négation a changé."))
    old = {p for p in PLACES if p in words(original)}
    new = {p for p in PLACES if p in words(suspect)}
    if old != new:
        alerts.append(alert("location", *args, "Les lieux cités diffèrent."))
    if not alerts and score < 0.5:
        alerts.append(alert("text", *args, "Texte très différent (à relire)."))
    return alerts


def estimate_offset(reference, suspect):
    """Décalage médian (ms) des sous-titres suspects par rapport à la référence."""
    deltas = []
    for cue in suspect:
        best = max(
            reference,
            key=lambda r: difflib.SequenceMatcher(
                None, words(r["text"]), words(cue["text"])
            ).ratio(),
            default=None,
        )
        if (
            best
            and difflib.SequenceMatcher(
                None, words(best["text"]), words(cue["text"])
            ).ratio()
            > 0.6
        ):
            deltas.append(cue["start_ms"] - best["start_ms"])
    return sorted(deltas)[len(deltas) // 2] if deltas else 0


def compare_cues(reference, suspect, ref_offset=0):
    """ref_offset : instant de référence moins instant de la requête."""
    alerts = []
    if not reference or not suspect:
        return alerts
    shifted = [{**c, "start_ms": c["start_ms"] + ref_offset,
                "end_ms": c["end_ms"] + ref_offset} for c in suspect]  # fmt: skip
    drift = estimate_offset(reference, shifted)
    if abs(drift) > 1000:
        alerts.append(
            alert("temporal", 0, "synchronisé", f"décalage {drift} ms", 0,
                  "Sous-titres décalés ; réaligner avant de conclure.")
        )  # fmt: skip
    for cue in shifted:
        start, end = cue["start_ms"] - drift, cue["end_ms"] - drift
        overlap = [
            r for r in reference
            if min(r["end_ms"], end) - max(r["start_ms"], start) > 300
        ]  # fmt: skip
        if overlap:
            original = " ".join(r["text"] for r in overlap)
            alerts += compare_text(original, cue["text"], cue["start_ms"] - ref_offset)
    return alerts


def extract_context(caption):
    text = normalize(caption or "")
    years = [int(y) for y in re.findall(r"\b(?:19|20)\d{2}\b", text)]
    month = next((n for name, n in MONTHS.items() if re.search(rf"\b{name}\b", text)),
                 None)  # fmt: skip
    for name, number in AMBIGUOUS.items():
        date = rf"\b{name}\s+(?:\d{{1,2}},?\s+)?(?:19|20)\d{{2}}\b"
        if month is None and re.search(date, text):
            month = number
    places = [p for p in PLACES if re.search(rf"\b{p}\b", text)]
    return {"years": years, "month": month, "places": places}


def check_context(caption, video):
    """video : title, location, event_date, publication_date, metadata_status."""
    found = extract_context(caption)
    alerts = []
    date = video.get("event_date") or video.get("publication_date")
    if date and found["years"]:
        if isinstance(date, str):
            date = dt.date.fromisoformat(date)
        claimed = (max(found["years"]), found["month"] or 12)
        if claimed[0] > date.year or (
            found["month"] and claimed > (date.year, date.month)
        ):
            alerts.append(
                alert("chronology", 0, str(date), caption, 1,
                      "La référence est antérieure à la période annoncée.")
            )  # fmt: skip
    location = video.get("location")
    claimed_places = found["places"]
    if (
        location
        and claimed_places
        and not any(p in normalize(location) for p in claimed_places)
    ):
        alerts.append(
            alert("location", 0, location, ", ".join(claimed_places), 1,
                  "Le lieu annoncé diffère du lieu documenté.")
        )  # fmt: skip
    if alerts and video.get("metadata_status") != "verified":
        for a in alerts:
            a["justification"] += " Métadonnée non vérifiée."
    return alerts


def transcribe(path, model="small"):
    """Optionnel : uv sync --extra ai.

    L'audio est extrait en WAV puis chargé via librosa (contourne un
    décodeur ``av`` incompatible). Le filtre de voix (VAD) est actif et
    les segments peu fiables (bruits d'ambiance) sont ignorés.
    """
    import tempfile
    from pathlib import Path

    from faster_whisper import WhisperModel

    from tracevideo.preprocess import extract_audio

    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "a.wav"
        extract_audio(path, wav)
        import librosa

        signal, _ = librosa.load(str(wav), sr=16000, mono=True)
        parts, _ = WhisperModel(model, compute_type="int8").transcribe(
            signal,
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 500},
        )
        cues = []
        for segment in parts:
            no_speech = float(segment.no_speech_prob)
            logprob = float(segment.avg_logprob)
            text = segment.text.strip()
            if not text or no_speech > 0.6 or logprob < -1.0:
                continue
            cues.append(
                {
                    "start_ms": int(segment.start * 1000),
                    "end_ms": int(segment.end * 1000),
                    "text": text,
                }
            )
        return cues


def semantic_similarity(a, b):
    """Optionnel : uv sync --extra ai."""
    from sentence_transformers import SentenceTransformer, util

    model = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")
    va, vb = model.encode([a, b])
    return float(util.cos_sim(va, vb))
