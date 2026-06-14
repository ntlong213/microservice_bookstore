"""Cross-encoder reranker with safe fallback."""
import logging
import os
from typing import Any

logger = logging.getLogger(__name__)


class SemanticReranker:
    def __init__(self, model_name: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"):
        self.model_name = model_name
        self.model = None
        self.enabled = os.environ.get("AI_ENABLE_CROSS_ENCODER", "0") == "1"

    def _ensure_model(self) -> bool:
        if self.model is not None:
            return True
        if not self.enabled:
            return False
        try:
            from sentence_transformers import CrossEncoder

            self.model = CrossEncoder(self.model_name)
            logger.info("Loaded reranker model: %s", self.model_name)
            return True
        except Exception as exc:
            logger.warning("Reranker model load failed: %s", exc)
            self.model = None
            return False

    def _fallback_score(self, query: str, text: str) -> float:
        q_tokens = {t for t in (query or "").lower().split() if len(t) >= 2}
        t_tokens = {t for t in (text or "").lower().split() if len(t) >= 2}
        if not q_tokens or not t_tokens:
            return 0.0
        inter = len(q_tokens & t_tokens)
        return inter / max(len(q_tokens), 1)

    def rerank(self, query: str, items: list[dict[str, Any]], top_k: int = 5) -> list[dict[str, Any]]:
        if not items:
            return []

        pairs = []
        docs = []
        for item in items:
            text = " ".join(
                [
                    str(item.get("name", "")),
                    str(item.get("category", "")),
                    str(item.get("product_type", "")),
                    str(item.get("tags", "")),
                    str(item.get("description", "")),
                ]
            ).strip()
            docs.append(text)
            pairs.append([query, text])

        scores: list[float]
        if self._ensure_model():
            try:
                raw_scores = self.model.predict(pairs)
                scores = [float(x) for x in raw_scores]
            except Exception as exc:
                logger.warning("Cross-encoder rerank failed, fallback lexical: %s", exc)
                scores = [self._fallback_score(query, d) for d in docs]
        else:
            scores = [self._fallback_score(query, d) for d in docs]

        enriched = []
        for item, score in zip(items, scores):
            row = dict(item)
            row["rerank_score"] = round(float(score), 6)
            # combine reranker + base score to keep personalization signal
            base_score = float(row.get("score", 0.0))
            row["final_score"] = 0.75 * float(score) + 0.25 * base_score
            enriched.append(row)

        enriched.sort(key=lambda x: -float(x.get("final_score", 0.0)))
        return enriched[:top_k]


semantic_reranker = SemanticReranker()
