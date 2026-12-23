"""Phase 7 : alignement temporel par vote de décalage et fusion."""

from collections import defaultdict


def align(hits, total, tolerance_ms=1000):
    """hits = [(t_requete, video_id, t_reference, score)].

    Retourne les candidats triés : score = somme des meilleurs scores des
    instants de la requête cohérents avec un même décalage, divisée par total.
    """
    by_video = defaultdict(list)
    for query_t, video_id, ref_t, score in hits:
        by_video[video_id].append((ref_t - query_t, query_t, ref_t, score))
    results = []
    for video_id, items in by_video.items():
        items.sort()
        best = None
        start = 0
        for end in range(len(items)):
            while items[end][0] - items[start][0] > tolerance_ms:
                start += 1
            top = {}
            for item in items[start : end + 1]:
                if item[1] not in top or item[3] > top[item[1]][3]:
                    top[item[1]] = item
            value = sum(i[3] for i in top.values())
            if best is None or value > best[0]:
                best = (value, list(top.values()))
        value, kept = best
        refs = [i[2] for i in kept]
        queries = [i[1] for i in kept]
        results.append(
            {
                "video_id": video_id,
                "score": round(min(value / max(total, 1), 1.0), 4),
                "coverage": round(len(kept) / max(total, 1), 3),
                "ref_start_ms": min(refs),
                "ref_end_ms": max(refs),
                "query_start_ms": min(queries),
                "offset_ms": sorted(i[0] for i in kept)[len(kept) // 2],
            }
        )
    return sorted(results, key=lambda r: -r["score"])


def fuse(visual, audio, lam=0.6):
    """Fusion des candidats ; les deux scores restent visibles."""
    merged = {}
    for name, results in (("visual", visual), ("audio", audio)):
        for r in results:
            entry = merged.setdefault(
                r["video_id"], {"video_id": r["video_id"], "visual": 0, "audio": 0}
            )
            entry[name] = r["score"]
            entry.setdefault("ref_start_ms", r["ref_start_ms"])
            entry.setdefault("ref_end_ms", r["ref_end_ms"])
    for e in merged.values():
        if visual and audio:
            e["score"] = round(lam * e["visual"] + (1 - lam) * e["audio"], 4)
        else:
            e["score"] = e["visual"] or e["audio"]
    return sorted(merged.values(), key=lambda e: -e["score"])
