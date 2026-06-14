"""
Hybrid recommendation engine with context-aware weight tuning.

Hybrid score combines 3 experts:
- Sequential model (RNN/LSTM/BiLSTM)
- Graph collaborative signals (Neo4j/in-memory)
- Semantic RAG signals (TF-IDF/vector search)
"""
import csv
import json
import math
import time
import unicodedata
from collections import defaultdict
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"
MODEL_DIR = DATA_DIR / "models"
DATA_DIR.mkdir(exist_ok=True)
MODEL_DIR.mkdir(exist_ok=True)

BEHAVIOR_FILE = DATA_DIR / "user_behaviors.csv"
MODEL_FILE = MODEL_DIR / "model_best.pth"
META_FILE = MODEL_DIR / "model_metadata.json"

CONTEXT_WEIGHTS = {
    # (lstm/model, graph, rag)
    "new_user": (0.1, 0.2, 0.7),
    "active_shopping": (0.6, 0.2, 0.2),
    "loyal_customer": (0.2, 0.6, 0.2),
}

ACTION_WEIGHT = {
    "view": 1.0,
    "click": 1.5,
    "add_to_cart": 2.0,
    "purchase": 3.0,
    "wishlist": 1.2,
    "compare": 1.3,
    "review": 2.5,
    "share": 1.1,
}


def _fold_text(value: str) -> str:
    text = str(value or "").lower()
    text = unicodedata.normalize("NFD", text)
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    return text.replace("đ", "d")


def load_behaviors() -> list:
    if not BEHAVIOR_FILE.exists():
        return []
    with open(BEHAVIOR_FILE, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def save_behavior(user_id: int, product_id: int, action: str):
    """Persist a new behavior event to CSV and sync to KB graph."""
    is_new = not BEHAVIOR_FILE.exists()
    with open(BEHAVIOR_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["user_id", "product_id", "action", "timestamp", "session_id"],
        )
        if is_new:
            writer.writeheader()
        writer.writerow(
            {
                "user_id": user_id,
                "product_id": product_id,
                "action": action,
                "timestamp": int(time.time()),
                "session_id": 0,
            }
        )
    try:
        from .graph import kb_graph

        kb_graph.record_behavior(user_id, product_id, action)
    except Exception:
        pass


def _load_meta() -> dict:
    if META_FILE.exists():
        with open(META_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {
        "best_model": "LSTM",
        "num_items": 42,
        "seq_length": 10,
        "embedding_dim": 64,
        "hidden_dim": 128,
    }


def _safe_int(value, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _text_value(value) -> str:
    if value is None:
        return ""
    if isinstance(value, dict):
        for key in ("name", "title", "slug", "id"):
            v = value.get(key)
            if v:
                return str(v)
        return ""
    if isinstance(value, list):
        return " ".join(str(v) for v in value if v is not None)
    return str(value)


def _infer_product_type(product: dict) -> str:
    raw = _text_value(product.get("product_type") or product.get("discriminator")).lower()
    if raw:
        return raw

    text = " ".join(
        [
            _text_value(product.get("name")),
            _text_value(product.get("category_name") or product.get("category")),
            _text_value(product.get("tags")),
        ]
    ).lower()
    if any(k in text for k in ("thoi trang", "thời trang", "giay", "giày", "shoe", "sneaker", "nike", "adidas")):
        return "fashion"
    if any(k in text for k in ("sach", "sách", "book", "truyen", "truyện", "tieu thuyet", "tiểu thuyết")):
        return "book"
    if any(k in text for k in ("dien tu", "điện tử", "laptop", "phone", "iphone", "samsung", "macbook")):
        return "electronic"
    return ""


def _matches_query_constraints(product: dict, constraints: dict) -> bool:
    categories = constraints.get("categories") or set()
    product_types = constraints.get("product_types") or set()
    required_terms = constraints.get("required_terms") or set()
    max_price = constraints.get("max_price")

    if not categories and not product_types and max_price is None:
        return True

    category = _fold_text(_text_value(product.get("category_name") or product.get("category")))
    ptype = _fold_text(_infer_product_type(product))
    name = _fold_text(_text_value(product.get("name")))
    tags = _fold_text(_text_value(product.get("tags")))
    desc = _fold_text(_text_value(product.get("description")))
    searchable = " ".join([category, ptype, name, tags, desc])
    categories = {_fold_text(c) for c in categories}
    product_types = {_fold_text(pt) for pt in product_types}
    required_terms = {_fold_text(term) for term in required_terms}

    if required_terms and not any(term in searchable for term in required_terms):
        return False

    category_match = (not categories) or any(c in searchable for c in categories)
    type_match = (not product_types) or any((ptype == pt) or (pt in ptype) or (pt in searchable) for pt in product_types)
    if categories and product_types:
        if not (category_match or type_match):
            return False
    elif not category_match or not type_match:
        return False
    if max_price is not None:
        try:
            if float(product.get("price", 0)) > max_price:
                return False
        except Exception:
            return False
    return True


def _normalize_score_map(scores: dict[int, float]) -> dict[int, float]:
    max_score = max(scores.values(), default=0.0)
    if max_score <= 0:
        return {}
    return {pid: float(score) / max_score for pid, score in scores.items() if score > 0}


def _semantic_score(query: str, products: list, top_k: int) -> dict[int, float]:
    if not query:
        return {}
    try:
        from .vector_store import vector_store

        if not vector_store.is_semantic_ready():
            return {}
        vector_store.add_products(products)
        hits = vector_store.search(query, max(top_k, 10))
        raw = {
            _safe_int(hit.get("product_id")): float(hit.get("score", 0.0))
            for hit in hits
            if _safe_int(hit.get("product_id")) > 0
        }
        return _normalize_score_map(raw)
    except Exception:
        return {}


def _model_score(user_id: int, all_products: list) -> dict:
    """Run trained sequential model for a user's interaction history."""
    behaviors = load_behaviors()
    user_seq = sorted(
        [b for b in behaviors if _safe_int(b.get("user_id")) == user_id],
        key=lambda r: _safe_int(r.get("timestamp")),
    )

    if not MODEL_FILE.exists() or not user_seq:
        return _baseline_score(user_seq)

    try:
        import torch
        from training.models import MODEL_REGISTRY

        meta = _load_meta()
        seq_len = meta.get("seq_length", 10)
        n_items = meta.get("num_items", 42)
        emb_dim = meta.get("embedding_dim", 64)
        hid_dim = meta.get("hidden_dim", 128)
        best_name = meta.get("best_model", "LSTM")

        model_cls = MODEL_REGISTRY[best_name]
        model = model_cls(n_items, emb_dim, hid_dim, dropout=0.0)
        model.load_state_dict(torch.load(MODEL_FILE, weights_only=True))
        model.eval()

        pids = [_safe_int(e.get("product_id")) for e in user_seq][-seq_len:]
        if len(pids) < seq_len:
            pids = [0] * (seq_len - len(pids)) + pids

        with torch.no_grad():
            x = torch.tensor([pids], dtype=torch.long)
            probs = torch.softmax(model(x)[0], dim=0).numpy()

        scores: dict[int, float] = {}
        for p in all_products:
            pid = _safe_int(p.get("id"))
            if 0 < pid < len(probs):
                scores[pid] = float(probs[pid])

        max_s = max(scores.values(), default=1.0) or 1.0
        return {pid: s / max_s for pid, s in scores.items()}
    except Exception:
        return _baseline_score(user_seq)


def _baseline_score(user_seq: list) -> dict:
    """Recency-weighted action score fallback when model is unavailable."""
    scores: dict[int, float] = defaultdict(float)
    n = len(user_seq)
    for i, event in enumerate(user_seq):
        pid = _safe_int(event.get("product_id"))
        if pid <= 0:
            continue
        recency = math.exp(-0.1 * (n - i - 1))
        scores[pid] += ACTION_WEIGHT.get(event.get("action", "view"), 1.0) * recency
    max_s = max(scores.values(), default=1.0) or 1.0
    return {pid: s / max_s for pid, s in scores.items()}


def _resolve_user_context(user_id: int | None, query: str, behaviors: list) -> tuple[str, tuple[float, float, float]]:
    query_text = (query or "").strip()
    if not user_id:
        if query_text:
            return "active_shopping", CONTEXT_WEIGHTS["active_shopping"]
        return "new_user", CONTEXT_WEIGHTS["new_user"]

    user_behaviors = [b for b in behaviors if _safe_int(b.get("user_id"), -1) == user_id]
    if query_text:
        return "active_shopping", CONTEXT_WEIGHTS["active_shopping"]
    if not user_behaviors:
        return "new_user", CONTEXT_WEIGHTS["new_user"]

    purchase_count = sum(1 for b in user_behaviors if b.get("action") == "purchase")
    if len(user_behaviors) >= 30 or purchase_count >= 5:
        return "loyal_customer", CONTEXT_WEIGHTS["loyal_customer"]

    last_actions = [
        b.get("action", "")
        for b in sorted(user_behaviors, key=lambda r: _safe_int(r.get("timestamp")))[-10:]
    ]
    if any(a in {"click", "add_to_cart", "compare", "wishlist"} for a in last_actions):
        return "active_shopping", CONTEXT_WEIGHTS["active_shopping"]

    return "new_user", CONTEXT_WEIGHTS["new_user"]


def get_recommendation_bundle(
    user_id: int | None,
    query: str,
    top_k: int,
    all_products: list,
) -> dict:
    """Compute hybrid recommendation rows and scoring metadata."""
    if not all_products:
        return {
            "recommendations": [],
            "context": "new_user",
            "weights": {"lstm": 0.1, "graph": 0.2, "rag": 0.7},
        }

    from .graph import kb_graph

    kb_graph.build_rag_index(all_products)
    behaviors = load_behaviors()
    context, (w_model, w_graph, w_rag) = _resolve_user_context(user_id, query, behaviors)
    constraints = kb_graph._parse_query_constraints(query) if query else {}

    m_sc = _model_score(user_id, all_products) if user_id else {}
    g_sc = kb_graph.get_graph_recommendations(user_id) if user_id else {}
    tfidf_sc = kb_graph.rag_search(query, top_k * 8) if query else {}
    sem_sc = _semantic_score(query, all_products, top_k * 8) if query else {}
    r_sc = defaultdict(float)
    for pid, score in tfidf_sc.items():
        r_sc[pid] += 0.35 * float(score)
    for pid, score in sem_sc.items():
        r_sc[pid] += 0.65 * float(score)

    seen = {
        _safe_int(b.get("product_id"))
        for b in behaviors
        if _safe_int(b.get("user_id"), -1) == (user_id or -1)
    }

    prod_map = {_safe_int(p.get("id")): p for p in all_products}
    candidates = [pid for pid in prod_map if pid not in seen and pid > 0]
    user_has_history = any(_safe_int(b.get("user_id"), -1) == (user_id or -1) for b in behaviors)

    results = []
    for pid in candidates:
        p = prod_map[pid]
        if query and not _matches_query_constraints(p, constraints):
            continue

        m = m_sc.get(pid, 0.0)
        g = g_sc.get(pid, 0.0)
        r = r_sc.get(pid, 0.0)

        if (not user_id and not query) or (user_id and not user_has_history and not query):
            # Cold-start fallback by stock as popularity proxy.
            final = float(prod_map.get(pid, {}).get("stock", 1)) / 200.0
        else:
            final = w_model * m + w_graph * g + w_rag * r

        if final > 0:
            results.append(
                {
                    "product_id": pid,
                    "name": p.get("name", ""),
                    "category": _text_value(p.get("category_name") or p.get("category")),
                    "product_type": _infer_product_type(p),
                    "price": float(p.get("price", 0)),
                    "score": round(final, 4),
                    "components": {
                        "model": round(m, 4),
                        "graph": round(g, 4),
                        "rag": round(r, 4),
                    },
                }
            )

    results.sort(key=lambda x: -x["score"])
    return {
        "recommendations": results[:top_k],
        "context": context,
        "weights": {
            "lstm": w_model,
            "graph": w_graph,
            "rag": w_rag,
        },
    }


def get_recommendations(
    user_id: int | None,
    query: str,
    top_k: int,
    all_products: list,
) -> list:
    """Backward-compatible wrapper returning only recommendation rows."""
    return get_recommendation_bundle(user_id, query, top_k, all_products)["recommendations"]
