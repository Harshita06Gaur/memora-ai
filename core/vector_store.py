import json
import os
from pathlib import Path

import faiss
import numpy as np


class VectorStore:
    def __init__(self, directory):
        self.directory = str(directory)
        Path(self.directory).mkdir(parents=True, exist_ok=True)
        self.index_path = os.path.join(self.directory, "index.faiss")
        self.meta_path = os.path.join(self.directory, "metadata.json")
        self.texts = []
        self.metadata = []
        self.index = None
        self._load()

    def _load(self):
        index_exists = os.path.exists(self.index_path)
        metadata_exists = os.path.exists(self.meta_path)
        if not index_exists and not metadata_exists:
            return
        if index_exists != metadata_exists:
            raise ValueError(
                "The FAISS index and metadata file are incomplete. "
                "Restore both files from backup or clear vector_db and re-index documents."
            )
        index = faiss.read_index(self.index_path)
        with open(self.meta_path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        texts = data.get("texts", [])
        metadata = data.get("metadata", [])
        if len(texts) != len(metadata) or len(texts) != index.ntotal:
            raise ValueError(
                "Vector index and metadata are inconsistent. Clear vector_db and re-index documents."
            )
        self.index = index
        self.texts = texts
        self.metadata = metadata

    def add(self, texts, vectors, metadata):
        if not texts:
            return
        if len(texts) != len(metadata):
            raise ValueError("Each text chunk must have exactly one metadata record.")
        vectors = np.asarray(vectors, dtype="float32")
        if vectors.ndim != 2 or vectors.shape[0] != len(texts):
            raise ValueError("Embedding matrix must have one row per text chunk.")
        if not np.isfinite(vectors).all():
            raise ValueError("Embeddings contain non-finite values.")
        if self.index is None:
            self.index = faiss.IndexFlatIP(vectors.shape[1])
        elif vectors.shape[1] != self.index.d:
            raise ValueError(
                f"Embedding dimension mismatch: index={self.index.d}, new={vectors.shape[1]}."
            )
        self.index.add(vectors)
        self.texts.extend(texts)
        self.metadata.extend(metadata)

    def has_document(self, document_id):
        """Return True when a file with this content hash is already indexed."""
        return any(item.get("document_id") == document_id for item in self.metadata)

    def document_count(self):
        """Count unique source files represented in the index."""
        identities = {
            item.get("document_id") or item.get("source")
            for item in self.metadata
            if item.get("document_id") or item.get("source")
        }
        return len(identities)

    def chunk_count(self):
        return len(self.texts)

    def search(self, query_vector, top_k=5):
        if self.is_empty():
            return []
        if top_k < 1:
            raise ValueError("top_k must be at least 1")
        query_vector = np.asarray(query_vector, dtype="float32")
        if query_vector.ndim == 1:
            query_vector = query_vector.reshape(1, -1)
        if query_vector.ndim != 2 or query_vector.shape[0] != 1:
            raise ValueError("Search expects exactly one query embedding.")
        if query_vector.shape[1] != self.index.d:
            raise ValueError("Query embedding dimension does not match the stored index.")
        scores, indices = self.index.search(query_vector, min(top_k, len(self.texts)))
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx >= 0:
                results.append({
                    "text": self.texts[int(idx)],
                    "metadata": self.metadata[int(idx)],
                    "score": float(score),
                })
        return results

    def save(self):
        if self.index is None:
            return
        # Write temporary files first to reduce the chance of a partial save.
        temp_index = self.index_path + ".tmp"
        temp_meta = self.meta_path + ".tmp"
        faiss.write_index(self.index, temp_index)
        with open(temp_meta, "w", encoding="utf-8") as handle:
            json.dump(
                {"texts": self.texts, "metadata": self.metadata},
                handle, ensure_ascii=False, indent=2,
            )
        os.replace(temp_index, self.index_path)
        os.replace(temp_meta, self.meta_path)

    def clear(self):
        self.index = None
        self.texts = []
        self.metadata = []
        for path in (self.index_path, self.meta_path):
            if os.path.exists(path):
                os.remove(path)

    def is_empty(self):
        return self.index is None or self.index.ntotal == 0
