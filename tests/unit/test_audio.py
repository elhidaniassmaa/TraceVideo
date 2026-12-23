from collections import Counter

import numpy as np

from tracevideo.audio import RATE, fingerprint, segments


def melody(seed, seconds=12):
    rng = np.random.default_rng(seed)
    t = np.arange(RATE // 4) / RATE
    fade = np.hanning(len(t)) ** 0.3  # évite les clics entre les notes
    notes = [
        fade * (0.3 * np.sin(2 * np.pi * f * t) + 0.2 * np.sin(2 * np.pi * g * t))
        for f, g in rng.integers(200, 5000, (seconds * 4, 2))
    ]
    return np.concatenate(notes).astype(np.float32)


def best_votes(reference, query):
    table = {}
    for h, t in fingerprint(reference):
        table.setdefault(h, []).append(t)
    votes = Counter(
        round((ref - t) / 200)
        for h, t in fingerprint(query)
        for ref in table.get(h, [])
    )
    return votes.most_common(1)[0] if votes else (0, 0)


def test_noisy_extract_is_located():
    reference = melody(1)
    noise = np.random.default_rng(0).normal(0, 0.02, 4 * RATE)
    query = reference[4 * RATE : 8 * RATE] + noise.astype(np.float32)
    slot, count = best_votes(reference, query)
    assert abs(slot * 200 - 4000) <= 200
    assert count > 5 * best_votes(reference, melody(2, 4))[1]


def test_mfcc_shape():
    assert segments(melody(1))[0][1].shape == (40,)
