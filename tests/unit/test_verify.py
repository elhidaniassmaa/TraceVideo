import pytest

from tracevideo.verify import check_context, compare_cues, compare_text


@pytest.mark.parametrize(
    ("original", "suspect", "kind"),
    [
        ("Le ministère a confirmé 15 cas.", "Le ministère a confirmé 150 cas.",
         "numeric"),
        ("La décision n'a pas été prise.", "La décision a été prise.", "negation"),
        ("Cela s'est passé à Rabat.", "Cela s'est passé à Casablanca.", "location"),
    ],
)  # fmt: skip
def test_changes(original, suspect, kind):
    assert kind in [a["type"] for a in compare_text(original, suspect)]


def test_identical_and_shifted():
    ref = [{"start_ms": 1000, "end_ms": 3000, "text": "Il pleut beaucoup ici"}]
    late = [{"start_ms": 6000, "end_ms": 8000, "text": "Il pleut beaucoup ici"}]
    assert compare_cues(ref, ref) == []
    assert [a["type"] for a in compare_cues(ref, late)] == ["temporal"]


def test_context():
    video = {"location": "Valence, Espagne", "publication_date": "2022-10-15",
             "metadata_status": "verified"}  # fmt: skip
    caption = "Des inondations à Casablanca en décembre 2026."
    kinds = {a["type"] for a in check_context(caption, video)}
    assert kinds == {"chronology", "location"}
