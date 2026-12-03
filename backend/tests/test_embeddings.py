import sys
from types import SimpleNamespace

from backend.rag.embeddings import EmbeddingService


def test_embedding_service_defers_model_loading_until_use(monkeypatch):
    calls = []

    class FakeSentenceTransformer:
        def __init__(self, model_name):
            calls.append(model_name)
            raise RuntimeError("load failed")

    monkeypatch.setitem(
        sys.modules,
        "sentence_transformers",
        SimpleNamespace(SentenceTransformer=FakeSentenceTransformer),
    )

    service = EmbeddingService(model_name="test-model")

    assert calls == []

    result = service.embed_query("hello")

    assert result == service._deterministic_fallback_embedding("hello")
    assert calls == ["test-model"]


def test_semantic_hash_embedding_ranks_relevant_policy_higher():
    service = EmbeddingService(model_name="test-model")
    q = service._deterministic_fallback_embedding("double charge duplicate debit refund")
    relevant = service._deterministic_fallback_embedding("Double Charge / Duplicate Debit: full refund mandatory")
    unrelated = service._deterministic_fallback_embedding("Annual maintenance card skimming cross-border foreign")

    def cosine(a, b):
        dot = sum(x * y for x, y in zip(a, b))
        na = sum(x * x for x in a) ** 0.5
        nb = sum(y * y for y in b) ** 0.5
        return dot / (na * nb)

    assert len(q) == 384
    assert cosine(q, relevant) > cosine(q, unrelated)


def test_vector_store_persistent_cosine_fallback(tmp_path, monkeypatch):
    from backend.rag import vector_store as vs_mod

    monkeypatch.setattr(vs_mod.settings, "CHROMA_PERSIST_DIR", str(tmp_path))
    monkeypatch.setitem(sys.modules, "chromadb", None)
    monkeypatch.setitem(sys.modules, "sentence_transformers", None)

    store = vs_mod.VectorStoreService()
    assert store.collection is None

    store.upsert_chunks(
        chunks=[
            {"chunk_id": "c1", "chunk_text": "RBI Clause 9(c) zero liability for unauthorized transactions."},
            {"chunk_id": "c2", "chunk_text": "Double charge duplicate debit refund under 25000 INR."},
        ],
        metadatas=[
            {"document_id": "d1", "title": "RBI Circular", "filename": "rbi.pdf", "category": "REG", "page_number": 1},
            {"document_id": "d2", "title": "Refund SOP", "filename": "refund.docx", "category": "POLICY", "page_number": 1},
        ],
    )
    assert (tmp_path / "vector_index.json").exists()

    # Reload a brand-new VectorStoreService instance from disk and search
    store2 = vs_mod.VectorStoreService()
    assert store2.count_vectors() == 2
    hits = store2.search_similar("double charge duplicate debit", top_k=2)
    assert len(hits) == 2
    assert hits[0]["chunk_id"] == "c2"
