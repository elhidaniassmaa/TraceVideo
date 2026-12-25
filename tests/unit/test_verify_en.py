from tracevideo.verify import check_context, extract_context


def test_english_context():
    video = {"location": "Valence, Espagne", "event_date": "2022-10-14"}
    alerts = check_context("Floods in Morocco, March 2026.", video)
    assert {a["type"] for a in alerts} == {"chronology", "location"}
    assert check_context("Floods in Valencia, Spain.", video) == []


def test_may_as_verb():
    assert extract_context("It may rain in 2026")["month"] is None
