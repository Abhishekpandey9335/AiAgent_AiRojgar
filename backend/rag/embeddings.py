"""Embedding model (FastEmbed, runs locally, free)."""
import os
from functools import lru_cache

from django.conf import settings

MODEL = os.getenv("EMBED_MODEL", "sentence-transformers/all-MiniLM-L6-v2")


def enabled():
    return os.getenv("VECTOR_SEARCH", "on").lower() != "off"


@lru_cache(maxsize=1)
def _model():
    from fastembed import TextEmbedding
    return TextEmbedding(MODEL, cache_dir=str(settings.BASE_DIR / "models"), threads=1)


def embed(texts):
    return [vector.tolist() for vector in _model().embed(list(texts), batch_size=32)]
