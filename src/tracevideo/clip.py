"""Descripteur CLIP (uv sync --extra ai)."""

from functools import lru_cache

from PIL import Image

from tracevideo.db import connect


@lru_cache(maxsize=1)
def _model():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer("clip-ViT-B-32")


def embed(path):
    with Image.open(path) as image:
        return _model().encode(image.convert("RGB"), normalize_embeddings=True)


def index_missing():
    """Ajoute le vecteur CLIP aux images qui ne l'ont pas encore."""
    from tracevideo.index import to_vector

    with connect() as db:
        rows = db.execute(
            "SELECT id, path FROM frames WHERE id NOT IN "
            "(SELECT frame_id FROM image_features WHERE kind='clip')"
        ).fetchall()
        for frame_id, path in rows:
            db.execute(
                "INSERT INTO image_features VALUES (%s,'clip','v1',%s::vector)",
                (frame_id, to_vector(embed(path))),
            )
    return len(rows)


if __name__ == "__main__":
    print({"images": index_missing()})
