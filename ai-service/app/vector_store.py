"""Vector Store - semantic retrieval with SentenceTransformer + Chroma/FAISS."""
import logging
from pathlib import Path
from typing import Any

import numpy as np

logger = logging.getLogger(__name__)

try:
    import chromadb
    CHROMA_AVAILABLE = True
except Exception as exc:
    logger.warning("ChromaDB import failed: %s", exc)
    CHROMA_AVAILABLE = False

try:
    import faiss
    FAISS_AVAILABLE = True
except Exception as exc:
    logger.warning("FAISS import failed: %s", exc)
    FAISS_AVAILABLE = False

DATA_DIR = Path(__file__).parent / "data"
CHROMA_PATH = DATA_DIR / "chroma"


class VectorStore:
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model_name = model_name
        self.model = None

        self.chroma_client = None
        self.chroma_collection = None

        self.faiss_index = None
        self.faiss_metadata: list[int] = []

        self.doc_map: dict[int, dict[str, Any]] = {}

        self._init_chroma()

    def is_semantic_ready(self) -> bool:
        return self.model is not None

    def _ensure_model(self) -> bool:
        if self.model is not None:
            return True
        try:
            from sentence_transformers import SentenceTransformer

            self.model = SentenceTransformer(self.model_name)
            logger.info("Loaded embedding model: %s", self.model_name)
            return True
        except Exception as exc:
            logger.warning("Embedding model load failed: %s", exc)
            self.model = None
            return False

    def _init_chroma(self):
        if not CHROMA_AVAILABLE:
            return
        try:
            CHROMA_PATH.mkdir(parents=True, exist_ok=True)
            self.chroma_client = chromadb.PersistentClient(path=str(CHROMA_PATH))
            self.chroma_collection = self.chroma_client.get_or_create_collection(
                name="products", metadata={"hnsw:space": "cosine"}
            )
            logger.info("ChromaDB initialized")
        except Exception as exc:
            logger.warning("ChromaDB initialization failed: %s", exc)
            self.chroma_client = None
            self.chroma_collection = None

    def _build_text(self, p: dict[str, Any]) -> str:
        return " ".join(
            [
                str(p.get("name", "")),
                str(p.get("brand", "")),
                str(p.get("brand_or_author", "")),
                str(p.get("category", "")),
                str(p.get("product_type", "")),
                str(p.get("tags", "")),
                str(p.get("description", "")),
            ]
        ).strip()

    def _encode(self, texts: list[str]) -> np.ndarray | None:
        if not texts or not self._ensure_model():
            return None
        try:
            emb = self.model.encode(texts, convert_to_numpy=True, normalize_embeddings=True)
            return emb.astype("float32")
        except Exception as exc:
            logger.warning("Embedding encode failed: %s", exc)
            return None

    def add_products(self, products: list[dict[str, Any]]):
        if not products:
            return

        docs = []
        ids = []
        metadatas = []
        self.doc_map = {}

        for p in products:
            try:
                pid = int(p.get("id"))
            except Exception:
                continue

            text = self._build_text(p)
            docs.append(text)
            ids.append(str(pid))
            meta = {
                "name": p.get("name", ""),
                "price": float(p.get("price", 0)),
                "category": p.get("category", ""),
                "product_type": p.get("product_type", ""),
                "tags": p.get("tags", ""),
            }
            metadatas.append(meta)
            self.doc_map[pid] = {
                "product_id": pid,
                "metadata": meta,
                "document": text,
            }

        embeddings_np = self._encode(docs)
        if embeddings_np is None:
            return

        if self.chroma_collection is not None:
            try:
                self.chroma_collection.upsert(
                    ids=ids,
                    embeddings=embeddings_np.tolist(),
                    metadatas=metadatas,
                    documents=docs,
                )
            except Exception as exc:
                logger.warning("Chroma upsert failed: %s", exc)

        if FAISS_AVAILABLE:
            try:
                dim = int(embeddings_np.shape[1])
                self.faiss_index = faiss.IndexFlatIP(dim)
                self.faiss_index.add(embeddings_np)
                self.faiss_metadata = [int(i) for i in ids]
            except Exception as exc:
                logger.warning("FAISS build failed: %s", exc)
                self.faiss_index = None
                self.faiss_metadata = []

    def search(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        if self.model is None or not query:
            return []

        q_emb = self._encode([query])
        if q_emb is None:
            return []

        if self.chroma_collection is not None:
            try:
                results = self.chroma_collection.query(
                    query_embeddings=q_emb.tolist(),
                    n_results=max(top_k, 1),
                )
                output = []
                ids = results.get("ids", [[]])[0]
                metas = results.get("metadatas", [[]])[0]
                docs = results.get("documents", [[]])[0]
                distances = results.get("distances", [[]])[0] if results.get("distances") else []
                for i, pid in enumerate(ids):
                    dist = float(distances[i]) if i < len(distances) else 1.0
                    sim = max(0.0, 1.0 - dist)
                    output.append(
                        {
                            "product_id": int(pid),
                            "metadata": metas[i] if i < len(metas) else {},
                            "score": sim,
                            "document": docs[i] if i < len(docs) else "",
                        }
                    )
                if output:
                    output.sort(key=lambda x: -x.get("score", 0.0))
                    return output[:top_k]
            except Exception as exc:
                logger.warning("Chroma search failed: %s", exc)

        if FAISS_AVAILABLE and self.faiss_index is not None:
            try:
                distances, indices = self.faiss_index.search(q_emb, max(top_k, 1))
                output = []
                for idx, score in zip(indices[0], distances[0]):
                    if idx < 0 or idx >= len(self.faiss_metadata):
                        continue
                    pid = self.faiss_metadata[idx]
                    payload = dict(self.doc_map.get(pid, {}))
                    payload.setdefault("product_id", pid)
                    payload["score"] = float(score)
                    output.append(payload)
                output.sort(key=lambda x: -x.get("score", 0.0))
                return output[:top_k]
            except Exception as exc:
                logger.warning("FAISS search failed: %s", exc)

        return []


vector_store = VectorStore()
