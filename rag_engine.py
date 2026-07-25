"""
Retrieval-Augmented Generation engine.

Maintains a FAISS index over document chunks derived from FIRs and crime
records (summary text, descriptions, OCR/extracted PDF text). Supports:
 - indexing / re-indexing documents
 - semantic top-k search
 - similar-case retrieval (find FIRs/crimes semantically close to a given one)

The index is persisted to disk (settings.VECTOR_DB_DIR) so it survives restarts.
For a small-to-medium KSP deployment (tens of thousands of records) a flat
FAISS index is fast enough; swap to IVF/HNSW for larger scale.
"""
import json
import os
import threading
from dataclasses import dataclass, asdict
from typing import List, Optional

import numpy as np

from app.config import settings
from app.ai.embeddings import embed_texts, embed_text

_LOCK = threading.Lock()


@dataclass
class DocChunk:
    doc_id: str
    doc_type: str          # "fir" | "crime_record"
    reference: str         # e.g. FIR number or crime record id
    text: str
    district: Optional[str] = None


class RAGEngine:
    def __init__(self):
        self.dim = 384  # all-MiniLM-L6-v2 output dim
        self.index = None
        self.chunks: List[DocChunk] = []
        os.makedirs(settings.VECTOR_DB_DIR, exist_ok=True)
        self._index_path = os.path.join(settings.VECTOR_DB_DIR, "faiss.index")
        self._meta_path = os.path.join(settings.VECTOR_DB_DIR, "meta.json")
        self._load()

    # ---------- persistence ----------
    def _load(self):
        import faiss
        if os.path.exists(self._index_path) and os.path.exists(self._meta_path):
            self.index = faiss.read_index(self._index_path)
            with open(self._meta_path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            self.chunks = [DocChunk(**c) for c in raw]
        else:
            self.index = faiss.IndexFlatIP(self.dim)
            self.chunks = []

    def _persist(self):
        import faiss
        faiss.write_index(self.index, self._index_path)
        with open(self._meta_path, "w", encoding="utf-8") as f:
            json.dump([asdict(c) for c in self.chunks], f, ensure_ascii=False)

    # ---------- indexing ----------
    def add_documents(self, docs: List[DocChunk]):
        if not docs:
            return
        with _LOCK:
            vectors = embed_texts([d.text for d in docs])
            self.index.add(vectors)
            self.chunks.extend(docs)
            self._persist()

    def upsert_document(self, doc: DocChunk):
        """Naive upsert: since FAISS flat index has no delete-by-id, we rebuild
        if the doc_id already exists. Fine for moderate reindex frequency."""
        existing_ids = {c.doc_id for c in self.chunks}
        if doc.doc_id in existing_ids:
            self.rebuild([c for c in self.chunks if c.doc_id != doc.doc_id] + [doc])
        else:
            self.add_documents([doc])

    def rebuild(self, docs: List[DocChunk]):
        import faiss
        with _LOCK:
            self.index = faiss.IndexFlatIP(self.dim)
            self.chunks = []
            if docs:
                vectors = embed_texts([d.text for d in docs])
                self.index.add(vectors)
                self.chunks = docs
            self._persist()

    # ---------- search ----------
    def search(self, query: str, top_k: int = 5, district_filter: Optional[str] = None) -> List[dict]:
        if self.index.ntotal == 0:
            return []
        qvec = embed_text(query).reshape(1, -1)
        # over-fetch then filter by district if needed
        k = min(top_k * 4, self.index.ntotal) if district_filter else min(top_k, self.index.ntotal)
        scores, idxs = self.index.search(qvec, k)
        results = []
        for score, idx in zip(scores[0], idxs[0]):
            if idx < 0 or idx >= len(self.chunks):
                continue
            chunk = self.chunks[idx]
            if district_filter and chunk.district and chunk.district.lower() != district_filter.lower():
                continue
            results.append({
                "doc_id": chunk.doc_id,
                "doc_type": chunk.doc_type,
                "reference": chunk.reference,
                "text": chunk.text,
                "score": float(score),
            })
            if len(results) >= top_k:
                break
        return results

    def similar_cases(self, reference_text: str, exclude_doc_id: Optional[str] = None, top_k: int = 5) -> List[dict]:
        results = self.search(reference_text, top_k=top_k + 1)
        if exclude_doc_id:
            results = [r for r in results if r["doc_id"] != exclude_doc_id]
        return results[:top_k]


_engine_singleton: Optional[RAGEngine] = None


def get_rag_engine() -> RAGEngine:
    global _engine_singleton
    if _engine_singleton is None:
        _engine_singleton = RAGEngine()
    return _engine_singleton
