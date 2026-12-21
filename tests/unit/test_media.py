import subprocess

import pytest

from tracevideo.media import probe


@pytest.mark.parametrize("sound", [True, False])
def test_media(tmp_path, sound):
    path = tmp_path / "sample.mp4"
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-f",
        "lavfi",
        "-i",
        "testsrc2=size=160x120:rate=10:duration=2",
    ]
    if sound:
        cmd += ["-f", "lavfi", "-i", "sine=frequency=440:duration=2"]
    subprocess.run(cmd + ["-c:v", "mpeg4", str(path)], check=True)
    row = probe(path)
    assert row["has_audio"] is sound
    assert (row["width"], row["height"]) == (160, 120)
    assert abs(row["duration_ms"] - 2000) < 100


def test_corrupt(tmp_path):
    path = tmp_path / "bad.mp4"
    path.write_bytes(b"invalid media")
    with pytest.raises(subprocess.CalledProcessError):
        probe(path)
