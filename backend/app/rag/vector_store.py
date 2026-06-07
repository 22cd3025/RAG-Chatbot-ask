import logging
import hashlib
from functools import lru_cache

import chromadb
from langchain_openai import OpenAIEmbeddings

from ..config import get_settings

logger = logging.getLogger(__name__)


class HashEmbeddings:
    """Tiny deterministic fallback for offline demos when no embedding model is available."""

    dimensions = 384

    def _embed(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        tokens = text.lower().split()
        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % self.dimensions
            vector[index] += 1.0
        norm = sum(value * value for value in vector) ** 0.5 or 1.0
        return [value / norm for value in vector]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)


@lru_cache
def get_embedding_function():
    settings = get_settings()
    if settings.embedding_provider.lower() == "openai":
        if not settings.openai_api_key:
            logger.warning("OPENAI_API_KEY missing; falling back to local BGE embeddings.")
        else:
            return OpenAIEmbeddings(model=settings.openai_embedding_model, api_key=settings.openai_api_key)
    try:
        from langchain_community.embeddings import HuggingFaceBgeEmbeddings

        return HuggingFaceBgeEmbeddings(model_name=settings.local_embedding_model, model_kwargs={"device": "cpu"})
    except Exception:
        logger.exception("Local embedding model failed; using hash embeddings for offline demo mode.")
        return HashEmbeddings()


@lru_cache
def get_chroma_client():
    settings = get_settings()
    return chromadb.PersistentClient(path=str(settings.chroma_path))


def collection_name(session_id: str) -> str:
    safe = "".join(c if c.isalnum() or c in {"_", "-"} else "_" for c in session_id)
    return f"{get_settings().collection_name}_{safe}"


def reset_session_collection(session_id: str):
    client = get_chroma_client()
    name = collection_name(session_id)
    try:
        client.delete_collection(name)
    except Exception:
        pass
    return client.get_or_create_collection(name)


def add_chunks(session_id: str, chunks: list[dict]) -> int:
    if not chunks:
        return 0
    collection = reset_session_collection(session_id)
    embedder = get_embedding_function()
    texts = [chunk["text"] for chunk in chunks]
    embeddings = embedder.embed_documents(texts)
    collection.add(
        ids=[chunk["id"] for chunk in chunks],
        documents=texts,
        metadatas=[chunk["metadata"] for chunk in chunks],
        embeddings=embeddings,
    )
    return len(chunks)


def retrieve_chunks(session_id: str, query: str, k: int = 8) -> list[dict]:
    collection = get_chroma_client().get_or_create_collection(collection_name(session_id))
    embedder = get_embedding_function()
    query_embedding = embedder.embed_query(query)
    result = collection.query(query_embeddings=[query_embedding], n_results=k)
    documents = result.get("documents", [[]])[0]
    metadatas = result.get("metadatas", [[]])[0]
    distances = result.get("distances", [[]])[0] if result.get("distances") else [None] * len(documents)
    return [
        {"text": doc, "metadata": meta, "distance": distance}
        for doc, meta, distance in zip(documents, metadatas, distances)
    ]
