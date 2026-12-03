import hashlib
import math
import re
from typing import List
from backend.config import settings
from backend.utils.logger import get_logger

logger = get_logger("riskmanager.rag.embeddings")


class EmbeddingService:
    """Generates 384-dimensional dense vector embeddings via SentenceTransformers or lightweight semantic hashing."""

    def __init__(self, model_name: str = None):
        self.model_name = model_name or settings.EMBEDDING_MODEL_NAME
        self._model = None

    def _load_model(self):
        if self._model is not None:
            return self._model

        try:
            from sentence_transformers import SentenceTransformer
            logger.info(f"Loading SentenceTransformers embedding model: {self.model_name}")
            self._model = SentenceTransformer(self.model_name)
        except Exception as e:
            logger.info(f"SentenceTransformers unavailable ({e}). Using lightweight 384d semantic hash embedder.")
            self._model = None

        return self._model

    def embed_query(self, text: str) -> List[float]:
        """Embeds single query string."""
        model = self._load_model()
        if model is not None:
            try:
                return model.encode(text, convert_to_numpy=True).tolist()
            except Exception as e:
                logger.error(f"Embedding query error: {e}")

        return self._deterministic_fallback_embedding(text)

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        """Batch embeds multiple texts."""
        model = self._load_model()
        if model is not None:
            try:
                return model.encode(texts, convert_to_numpy=True).tolist()
            except Exception as e:
                logger.error(f"Batch embedding error: {e}")

        return [self._deterministic_fallback_embedding(t) for t in texts]

    def _deterministic_fallback_embedding(self, text: str) -> List[float]:
        """Generates an L2-normalized 384-dim semantic feature-hash vector (zero heavy ML deps)."""
        dims = 384
        vec = [0.0] * dims
        normalized = (text or "").lower()
        tokens = re.findall(r"[a-z0-9]+", normalized)

        # Combine unigrams, bigrams, and character 3-grams for lexical + subword similarity
        features = list(tokens)
        features.extend(f"{tokens[i]}_{tokens[i + 1]}" for i in range(len(tokens) - 1))
        for tok in tokens:
            if len(tok) >= 4:
                features.extend(tok[i:i + 3] for i in range(len(tok) - 2))

        if not features:
            features = [normalized or "empty"]

        for feat in features:
            digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
            idx = int.from_bytes(digest[:4], "little") % dims
            sign = 1.0 if (digest[4] & 1) == 0 else -1.0
            weight = 1.5 if "_" not in feat and len(feat) > 3 else 1.0
            vec[idx] += sign * weight

        norm = math.sqrt(sum(v * v for v in vec))
        if norm > 0:
            vec = [round(v / norm, 6) for v in vec]
        return vec
