"""Télécharge quelques vidéos sous licence libre depuis Wikimedia Commons.

Produit data/metadata/wikimedia.csv, à VÉRIFIER à la main avant ingestion
(lieu et date de l'événement ne sont pas fournis de façon fiable par l'API).
"""

import argparse
import csv
import time
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlparse

import requests

API = "https://commons.wikimedia.org/w/api.php"
HEADERS = {
    "User-Agent": "TraceVideo/0.1 (https://github.com/elhidaniassmaa/TraceVideo)"
}
MAX_WAIT = 120  # secondes — au-delà on abandonne la vidéo
FREE = ("cc0", "cc by", "public domain", "pd")
FIELDS = [
    "file",
    "title",
    "source",
    "source_url",
    "license",
    "language",
    "location",
    "event_date",
    "publication_date",
    "metadata_status",
    "subtitles",
]


def _retry_wait(response, attempt):
    """Retourne le nombre de secondes à attendre, ou None si > MAX_WAIT."""
    header = response.headers.get("Retry-After", "")
    if header:
        try:
            seconds = int(header)
        except ValueError:
            try:
                seconds = (
                    parsedate_to_datetime(header)
                    - parsedate_to_datetime(response.headers.get("Date", ""))
                ).total_seconds()
                seconds = max(0, int(seconds))
            except (TypeError, ValueError):
                seconds = 30 * (2**attempt)  # fallback exponentiel
    else:
        seconds = 30 if attempt == 0 else 60
    if seconds > MAX_WAIT:
        return None
    return seconds


def download_with_retry(url):
    """Télécharge url en streaming. Retourne le contenu ou None après 3 échecs."""
    for attempt in range(3):
        try:
            with requests.get(url, headers=HEADERS, stream=True, timeout=60) as r:
                if r.status_code == 429:
                    wait = _retry_wait(r, attempt)
                    if wait is None:
                        print(f"  429 — Retry-After > {MAX_WAIT} s, vidéo ignorée")
                        return None
                    print(f"  429 — attente {wait} s (essai {attempt + 1}/3)…")
                    time.sleep(wait)
                    continue
                r.raise_for_status()
                return b"".join(r.iter_content(1 << 20))
        except requests.HTTPError as exc:
            print(f"  Erreur HTTP {exc.response.status_code} — vidéo ignorée")
            return None
    print("  3 essais épuisés — vidéo ignorée")
    return None


def _api(params):
    """Interroge l'API en réessayant quand CirrusSearch est saturé."""
    import time as _time

    last_error = None
    for attempt in range(5):
        response = requests.get(API, params=params, headers=HEADERS, timeout=30)
        response.raise_for_status()
        data = response.json()
        error = data.get("error", {})
        if not error:
            return data
        last_error = error.get("code", "unknown")
        wait = min(20 * (attempt + 1), 60)
        print(f"  API indisponible ({last_error}) — nouvel essai dans {wait} s")
        _time.sleep(wait)
    print(f"  API indisponible après 5 essais ({last_error})")
    return {}


def search(query, limit):
    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": f"filetype:video {query}",
        "gsrnamespace": 6,
        "gsrlimit": limit,
        "prop": "imageinfo",
        "iiprop": "url|size|extmetadata",
    }
    return _api(params).get("query", {}).get("pages", {}).values()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("query")
    parser.add_argument("--limit", type=int, default=5)
    parser.add_argument("--max-mb", type=int, default=100)
    args = parser.parse_args()
    folder = Path("data/metadata")
    folder.mkdir(parents=True, exist_ok=True)
    rows = []
    for page in search(args.query, args.limit):
        info = page["imageinfo"][0]
        meta = info.get("extmetadata", {})
        license_name = meta.get("LicenseShortName", {}).get("value", "")
        if not license_name.lower().startswith(FREE):
            continue
        if info["size"] > args.max_mb * 1_000_000:
            continue
        name = f"wm_{page['pageid']}{Path(urlparse(info['url']).path).suffix}"
        content = download_with_retry(info["url"])
        if content is None:
            continue
        with open(folder / name, "wb") as f:
            f.write(content)
        rows.append(
            {
                "file": name,
                "title": page["title"].removeprefix("File:"),
                "source": "Wikimedia Commons",
                "source_url": info["descriptionurl"],
                "license": license_name,
                "metadata_status": "declared",
            }
        )
        print("OK", name, license_name)
        time.sleep(2)
    with open(folder / "wikimedia.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, FIELDS)
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
