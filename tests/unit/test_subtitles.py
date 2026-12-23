from tracevideo.subtitles import parse_subtitles


def test_srt_and_vtt():
    srt = "1\n00:00:01,000 --> 00:00:02,500\n<i>Bonjour</i>\n"
    vtt = "WEBVTT\n\n00:03.000 --> 00:04.000\nSalut\n"
    assert parse_subtitles(srt) == [
        {"start_ms": 1000, "end_ms": 2500, "text": "Bonjour"}
    ]
    assert parse_subtitles(vtt)[0]["start_ms"] == 3000
