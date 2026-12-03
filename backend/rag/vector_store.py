import json
import os
from typing import List, Dict, Any, Optional
from backend.config import settings
from backend.utils.logger import get_logger
from backend.rag.embeddings import EmbeddingService

logger = get_logger("riskmanager.rag.vector_store")


class VectorStoreService:
    """Manages ChromaDB vector store or lightweight persistent cosine vector index."""

    def __init__(self):
        self.persist_dir = settings.CHROMA_PERSIST_DIR
        self.index_file = os.path.join(self.persist_dir, "vector_index.json")
        self.embedding_service = EmbeddingService()
        self.client = None
        self.collection = None
        self._memory_store: List[Dict[str, Any]] = []
        self._init_chroma()
        if self.collection is None:
            self._load_disk_index()

    def _init_chroma(self):
        try:
            import chromadb
            os.makedirs(self.persist_dir, exist_ok=True)
            self.client = chromadb.PersistentClient(path=self.persist_dir)
            self.collection = self.client.get_or_create_collection(
                name="risk_manager_knowledge_base",
                metadata={"hnsw:space": "cosine"}
            )
            logger.info("ChromaDB vector store collection initialized.")
        except Exception as e:
            logger.info(f"ChromaDB unavailable ({e}). Using persistent lightweight cosine vector store.")
            self.client = None
            self.collection = None

    def _load_disk_index(self) -> None:
        if os.path.exists(self.index_file):
            try:
                with open(self.index_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, list):
                    self._memory_store = data
            except Exception as e:
                logger.warning(f"Failed loading local vector index ({e}). Starting fresh.")

    def _save_disk_index(self) -> None:
        try:
            os.makedirs(self.persist_dir, exist_ok=True)
            with open(self.index_file, "w", encoding="utf-8") as f:
                json.dump(self._memory_store, f)
        except Exception as e:
            logger.warning(f"Failed saving local vector index: {e}")

    def count_vectors(self) -> int:
        if self.collection is not None:
            try:
                return int(self.collection.count())
            except Exception:
                pass
        return len(self._memory_store)

    def get_engine_info(self) -> Dict[str, Any]:
        using_chroma = self.collection is not None
        has_st = self.embedding_service._model is not None
        return {
            "vector_engine": "ChromaDB HNSW" if using_chroma else "Persistent Cosine Index",
            "embedding_engine": settings.EMBEDDING_MODEL_NAME if has_st else "SemanticHash-384d (Zero-Overhead)",
            "dimensions": 384,
            "indexed_vectors": self.count_vectors(),
            "similarity_metric": "Cosine Similarity"
        }

    def upsert_chunks(self, chunks: List[Dict[str, Any]], metadatas: List[Dict[str, Any]]) -> List[str]:
        """Inserts or updates chunk embeddings and metadata into vector store."""
        if not chunks:
            return []

        ids = [c["chunk_id"] for c in chunks]
        texts = [c["chunk_text"] for c in chunks]
        embeddings = self.embedding_service.embed_documents(texts)

        if self.collection is not None:
            try:
                self.collection.upsert(
                    ids=ids,
                    embeddings=embeddings,
                    documents=texts,
                    metadatas=metadatas
                )
                logger.info(f"Upserted {len(chunks)} chunks into ChromaDB collection.")
                return ids
            except Exception as e:
                logger.error(f"ChromaDB upsert error: {e}")

        # Persistent lightweight vector store (deduplicated by chunk ID)
        existing_by_id = {item["id"]: idx for idx, item in enumerate(self._memory_store)}
        for i in range(len(chunks)):
            entry = {
                "id": ids[i],
                "text": texts[i],
                "metadata": metadatas[i],
                "embedding": embeddings[i]
            }
            if ids[i] in existing_by_id:
                self._memory_store[existing_by_id[ids[i]]] = entry
            else:
                existing_by_id[ids[i]] = len(self._memory_store)
                self._memory_store.append(entry)
        self._save_disk_index()
        logger.info(f"Upserted {len(chunks)} chunks into persistent cosine vector store.")
        return ids

    def add_documents(self, chunks: List[Dict[str, Any]]) -> bool:
        """Backward-compatible wrapper for DocumentLoaderService chunks."""
        if not chunks:
            return False
        formatted = []
        metas = []
        for c in chunks:
            formatted.append({
                "chunk_id": c.get("chunk_id"),
                "chunk_text": c.get("content") or c.get("chunk_text", "")
            })
            metas.append(c.get("metadata", {}))
        return len(self.upsert_chunks(formatted, metas)) > 0

    def query(self, query_text: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Backward-compatible wrapper returning normalized search results."""
        hits = self.search_similar(query_text=query_text, top_k=top_k)
        return [
            {
                "document_id": h.get("metadata", {}).get("document_id", h.get("chunk_id", "")),
                "content": h.get("chunk_text", ""),
                "metadata": h.get("metadata", {}),
                "score": h.get("similarity_score", 0.0)
            }
            for h in hits
        ]

    def search_similar(self, query_text: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Queries ChromaDB or persistent cosine store and returns top K matches."""
        query_embedding = self.embedding_service.embed_query(query_text)

        if self.collection is not None:
            try:
                count = self.collection.count()
                if count == 0:
                    return []
                results = self.collection.query(
                    query_embeddings=[query_embedding],
                    n_results=min(top_k, count)
                )
                formatted = []
                if results and "documents" in results and results["documents"]:
                    docs = results["documents"][0]
                    metas = results["metadatas"][0] if "metadatas" in results else [{}] * len(docs)
                    ids = results["ids"][0] if "ids" in results else [""] * len(docs)
                    distances = results["distances"][0] if "distances" in results and results["distances"] else [0.0] * len(docs)

                    for idx in range(len(docs)):
                        dist = float(distances[idx]) if distances else 0.1
                        score = round(max(0.0, min(1.0, 1.0 - dist)), 4)
                        formatted.append({
                            "chunk_id": ids[idx],
                            "chunk_text": docs[idx],
                            "metadata": metas[idx],
                            "similarity_score": score
                        })
                return formatted
            except Exception as e:
                logger.error(f"ChromaDB search failed ({e}). Falling back to cosine similarity search.")

        # Reload disk index if empty (e.g., seeded by another process)
        if not self._memory_store:
            self._load_disk_index()

        # In-memory cosine similarity calculation
        results = []
        for item in self._memory_store:
            score = self._cosine_sim(query_embedding, item["embedding"])
            results.append({
                "chunk_id": item["id"],
                "chunk_text": item["text"],
                "metadata": item["metadata"],
                "similarity_score": round(max(0.0, score), 4)
            })
        results.sort(key=lambda x: x["similarity_score"], reverse=True)
        return results[:top_k]

    def _cosine_sim(self, v1: List[float], v2: List[float]) -> float:
        dot = sum(a * b for a, b in zip(v1, v2))
        n1 = sum(a * a for a in v1) ** 0.5
        n2 = sum(b * b for b in v2) ** 0.5
        return (dot / (n1 * n2)) if n1 > 0 and n2 > 0 else 0.0
