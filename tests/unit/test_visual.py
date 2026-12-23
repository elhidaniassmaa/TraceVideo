import cv2
import numpy as np

from tracevideo.visual import describe, orb_inliers, similarity


def scene(seed):
    rng = np.random.default_rng(seed)
    image = np.full((240, 320, 3), rng.integers(0, 255, 3), dtype=np.uint8)
    for _ in range(40):
        x, y = rng.integers(0, 280), rng.integers(0, 200)
        color = tuple(int(c) for c in rng.integers(0, 255, 3))
        cv2.rectangle(image, (int(x), int(y)), (int(x) + 40, int(y) + 30), color, -1)
    return image


def test_similar_beats_different(tmp_path):
    base = scene(1)
    for name, image in {
        "a": base,
        "b": cv2.convertScaleAbs(base, alpha=1.0, beta=10),
        "c": scene(2),
    }.items():
        cv2.imwrite(str(tmp_path / f"{name}.png"), image)
    a, b, c = (describe(tmp_path / f"{n}.png") for n in "abc")
    assert similarity(a, b) > similarity(a, c)
    assert len(a["hog"]) == 1764
    assert orb_inliers(tmp_path / "a.png", tmp_path / "b.png") > 20
