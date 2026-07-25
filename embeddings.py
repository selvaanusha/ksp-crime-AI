"""
Embedding model wrapper. Uses SentenceTransformers (all-MiniLM-L6-v2 by default)
to embed FIR text, crime descriptions, and chat queries for semantic search.
"""
from functools import lru_cache
from typing import List

import numpy as np

from app.config import settings


@lru_cache
def _get_model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(settings.EMBEDDING_MODEL)


def embed_texts(texts: List[str]) -> np.ndarray:
    """Returns an (N, D) float32 numpy array of L2-normalized embeddings."""
    model = _get_model()
    vectors = model.encode(texts, convert_to_numpy=True, show_progress_bar=False)
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms[norms == 0] = 1e-9
    return (vectors / norms).astype("float32")


def embed_text(text: str) -> np.ndarray:
    return embed_texts([text])[0]
