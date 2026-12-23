"""Phase 4 : descripteurs visuels (pHash, HSV, LBP, HOG) et vérification ORB."""

import cv2
import imagehash
import numpy as np
from PIL import Image
from skimage.feature import hog, local_binary_pattern

VERSION = "v1"
WEIGHTS = {"hsv": 0.4, "lbp": 0.3, "hog": 0.3}


def _unit(v):
    v = np.asarray(v, dtype=np.float32).ravel()
    norm = np.linalg.norm(v)
    return v / norm if norm else v


def describe(path):
    """Retourne les vecteurs normalisés d'une image."""
    image = cv2.imread(str(path))
    if image is None:
        raise ValueError("Image illisible")
    image = cv2.resize(image, (128, 128))
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV)
    hist = cv2.calcHist([hsv], [0, 1, 2], None, [8, 4, 4], [0, 180, 0, 256, 0, 256])

    lbp = local_binary_pattern(gray, P=8, R=1, method="uniform")
    cells = []
    for row in np.split(lbp, 4, axis=0):
        for cell in np.split(row, 4, axis=1):
            cells.append(np.histogram(cell, bins=10, range=(0, 10))[0])

    shape = hog(gray, orientations=9, pixels_per_cell=(16, 16), cells_per_block=(2, 2))
    bits = imagehash.phash(Image.fromarray(gray)).hash.ravel()

    return {
        # racine carrée : le cosinus devient le coefficient de Bhattacharyya
        "hsv": _unit(np.sqrt(hist.ravel() / hist.sum())),
        "lbp": _unit(np.sqrt(np.asarray(cells).ravel())),
        "hog": _unit(shape),
        "phash": _unit(np.where(bits, 1.0, -1.0)),
    }


def similarity(a, b):
    """Score CFT entre deux descriptions (1 = identiques)."""
    return float(sum(w * np.dot(a[k], b[k]) for k, w in WEIGHTS.items()))


def orb_inliers(path_a, path_b):
    """Nombre de points ORB cohérents géométriquement (RANSAC)."""
    orb = cv2.ORB_create(1000)
    a = cv2.imread(str(path_a), cv2.IMREAD_GRAYSCALE)
    b = cv2.imread(str(path_b), cv2.IMREAD_GRAYSCALE)
    ka, da = orb.detectAndCompute(a, None)
    kb, db = orb.detectAndCompute(b, None)
    if da is None or db is None:
        return 0
    matches = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True).match(da, db)
    if len(matches) < 8:
        return 0
    src = np.float32([ka[m.queryIdx].pt for m in matches])
    dst = np.float32([kb[m.trainIdx].pt for m in matches])
    _, mask = cv2.findHomography(src, dst, cv2.RANSAC, 5.0)
    return int(mask.sum()) if mask is not None else 0
