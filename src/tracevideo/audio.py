"""Phase 5 : empreinte audio (méthode principale) et MFCC (comparaison)."""

import librosa
import numpy as np
from scipy.ndimage import maximum_filter

VERSION = "v1"
RATE = 22050
HOP = 512


def load(path):
    signal, _ = librosa.load(path, sr=RATE, mono=True)
    return signal


def fingerprint(signal, fan=5):
    """Paires de pics spectraux -> [(hash, t_ms)]."""
    if len(signal) < 2048:
        return []
    spec = np.abs(librosa.stft(signal, n_fft=2048, hop_length=HOP))
    if spec.max() < 1e-4:  # silence
        return []
    db = librosa.amplitude_to_db(spec, ref=np.max)
    peaks = (db == maximum_filter(db, size=(31, 15))) & (db > -30)
    freqs, times = np.nonzero(peaks)
    order = np.lexsort((freqs, times))
    freqs, times = freqs[order], times[order]
    result = []
    for i in range(len(times)):
        paired = 0
        for j in range(i + 1, len(times)):
            delta = int(times[j] - times[i])
            if delta > 100 or paired == fan:
                break
            if delta < 1:
                continue
            key = (int(freqs[i]) << 24) | (int(freqs[j]) << 8) | delta
            result.append((key, int(times[i] * HOP * 1000 / RATE)))
            paired += 1
    return result


def segments(signal, length=5.0, step=2.5):
    """Vecteurs MFCC (moyennes + écarts-types, 40 dimensions) par segment."""
    size, hop = int(length * RATE), int(step * RATE)
    result = []
    for start in range(0, max(len(signal) - hop, 1), hop):
        part = signal[start : start + size]
        if len(part) < RATE or np.sqrt(np.mean(part**2)) < 1e-3:
            continue
        mfcc = librosa.feature.mfcc(y=part, sr=RATE, n_mfcc=20)
        vec = np.concatenate([mfcc.mean(axis=1), mfcc.std(axis=1)])
        vec = (vec - vec.mean()) / (vec.std() + 1e-9)
        result.append((int(start * 1000 / RATE), vec / np.linalg.norm(vec)))
    return result


def spectral_summary(signal):
    """Descripteurs pour l'analyse expérimentale."""
    f = librosa.feature
    return {
        "rms": float(f.rms(y=signal).mean()),
        "zcr": float(f.zero_crossing_rate(signal).mean()),
        "centroid": float(f.spectral_centroid(y=signal, sr=RATE).mean()),
        "bandwidth": float(f.spectral_bandwidth(y=signal, sr=RATE).mean()),
        "rolloff": float(f.spectral_rolloff(y=signal, sr=RATE).mean()),
    }
