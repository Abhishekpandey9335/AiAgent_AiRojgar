"""Chroma vector database. Knowledge is saved on disk; user uploads stay in memory only."""
import logging
import os
from functools import lru_cache

from django.conf import settings

from . import embeddings

log = logging.getLogger(__name__)


def index_dir():
    return str(settings.BASE_DIR / "chroma_db")


@lru_cache(maxsize=2)
def _client(persistent):
    import chromadb
    from chromadb.config import Settings
    config = Settings(anonymized_telemetry=False)
    return chromadb.PersistentClient(path=index_dir(), settings=config) if persistent \
        else chromadb.EphemeralClient(settings=config)


def _collection(name, persistent):
    return _client(persistent).get_or_create_collection(
        name, metadata={"hnsw:space": "cosine"}, embedding_function=None)


def replace(name, ids, texts, metadatas):
    client = _client(True)
    if name in [c.name for c in client.list_collections()]:
        client.delete_collection(name)
    add(name, ids, texts, metadatas, persistent=True)


def add(name, ids, texts, metadatas, persistent=False):
    collection = _collection(name, persistent)
    for start in range(0, len(ids), 500):
        end = start + 500
        collection.add(ids=ids[start:end], documents=texts[start:end], metadatas=metadatas[start:end],
                       embeddings=embeddings.embed(texts[start:end]))


def delete(name, where):
    try:
        _collection(name, False).delete(where=where)
    except Exception:
        log.exception("Could not delete vectors")


def search(name, query, k=3, where=None, persistent=True):
    """Returns [(document, metadata, similarity)], best first. Empty list if unavailable."""
    if not embeddings.enabled() or (persistent and not os.path.isdir(index_dir())):
        return []
    try:
        result = _client(persistent).get_collection(name, embedding_function=None).query(
            query_embeddings=embeddings.embed([query]), n_results=k, where=where,
            include=["documents", "metadatas", "distances"])
        return [(doc, meta, 1 - distance) for doc, meta, distance in
                zip(result["documents"][0], result["metadatas"][0], result["distances"][0])]
    except Exception:
        log.exception("Vector search failed, using keyword search only")
        return []
