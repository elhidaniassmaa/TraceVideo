from tracevideo.align import align, fuse


def test_offset_vote():
    hits = [(t * 1000, 12, 85000 + t * 1000, 0.9) for t in (0, 1, 2, 4)]
    hits.append((3000, 8, 225000, 0.95))
    best = align(hits, 5)[0]
    assert best["video_id"] == 12
    assert best["offset_ms"] == 85000
    assert best["coverage"] == 0.8


def test_fusion_keeps_both_scores():
    item = {"video_id": 1, "ref_start_ms": 0, "ref_end_ms": 1}
    result = fuse([{**item, "score": 1.0}], [{**item, "score": 0.5}])
    assert result[0]["score"] == 0.8
    assert (result[0]["visual"], result[0]["audio"]) == (1.0, 0.5)
