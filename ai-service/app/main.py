"""FastAPI entrypoint for AI service with v1 API aliases and UUID compatibility."""
import json
import logging
import os
import subprocess
import sys
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import Optional

import requests
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from .graph import kb_graph
from .models import BehaviorEvent, ChatbotRequest
from .recommender import get_recommendation_bundle, save_behavior

logger = logging.getLogger(__name__)
PRODUCT_SERVICE_URL = os.environ.get("PRODUCT_SERVICE_URL", "http://product-service:8000")
SERVICE_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = SERVICE_ROOT / "app" / "data"
MAPPING_FILE = DATA_DIR / "id_mapping.json"
TRAIN_LOG_FILE = SERVICE_ROOT / "app" / "data" / "models" / "train_last.log"
TRAIN_LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

_id_lock = Lock()
_id_maps_loaded = False
_product_ext_to_int: dict[str, int] = {}
_product_int_to_ext: dict[int, str] = {}
_user_ext_to_int: dict[str, int] = {}
_user_int_to_ext: dict[int, str] = {}
_next_product_id = 1
_next_user_id = 1
_train_lock = Lock()
_train_process: subprocess.Popen | None = None
_train_log_handle = None
_train_state = "idle"
_train_started_at: Optional[str] = None
_train_finished_at: Optional[str] = None
_train_last_returncode: Optional[int] = None


def _load_id_maps(force: bool = False) -> None:
    global _id_maps_loaded, _next_product_id, _next_user_id
    if _id_maps_loaded and not force:
        return
    if not MAPPING_FILE.exists():
        _id_maps_loaded = True
        return
    try:
        data = json.loads(MAPPING_FILE.read_text(encoding="utf-8"))
    except Exception as exc:
        logger.warning("Cannot load AI id mapping: %s", exc)
        _id_maps_loaded = True
        return

    with _id_lock:
        if force:
            _product_ext_to_int.clear()
            _product_int_to_ext.clear()
            _user_ext_to_int.clear()
            _user_int_to_ext.clear()

        for external_id, internal_id in data.get("products", {}).items():
            internal = int(internal_id)
            external = str(external_id)
            _product_ext_to_int[external] = internal
            _product_int_to_ext[internal] = external
        for external_id, internal_id in data.get("users", {}).items():
            internal = int(internal_id)
            external = str(external_id)
            _user_ext_to_int[external] = internal
            _user_int_to_ext[internal] = external

        _next_product_id = max(_product_int_to_ext.keys(), default=0) + 1
        _next_user_id = max(_user_int_to_ext.keys(), default=0) + 1
        _id_maps_loaded = True


def _assign_product_id(external_id: str) -> int:
    global _next_product_id
    _load_id_maps()
    with _id_lock:
        if external_id in _product_ext_to_int:
            return _product_ext_to_int[external_id]
        internal_id = _next_product_id
        _next_product_id += 1
        _product_ext_to_int[external_id] = internal_id
        _product_int_to_ext[internal_id] = external_id
        return internal_id


def _assign_user_id(external_id: str) -> int:
    global _next_user_id
    _load_id_maps()
    with _id_lock:
        if external_id in _user_ext_to_int:
            return _user_ext_to_int[external_id]
        internal_id = _next_user_id
        _next_user_id += 1
        _user_ext_to_int[external_id] = internal_id
        _user_int_to_ext[internal_id] = external_id
        return internal_id


def _to_internal_user_id(user_id: Optional[str | int]) -> Optional[int]:
    if user_id is None:
        return None
    raw = str(user_id).strip()
    if not raw:
        return None
    if raw.isdigit():
        internal = int(raw)
        _user_ext_to_int.setdefault(raw, internal)
        _user_int_to_ext.setdefault(internal, raw)
        return internal
    return _assign_user_id(raw)


def _to_internal_product_id(product_id: Optional[str | int]) -> Optional[int]:
    if product_id is None:
        return None
    raw = str(product_id).strip()
    if not raw:
        return None
    if raw.isdigit():
        internal = int(raw)
        _product_ext_to_int.setdefault(raw, internal)
        _product_int_to_ext.setdefault(internal, raw)
        return internal
    return _assign_product_id(raw)


def _to_external_product_id(product_id: Optional[int | str]) -> Optional[str]:
    _load_id_maps()
    if product_id is None:
        return None
    try:
        internal = int(product_id)
    except (TypeError, ValueError):
        return str(product_id)
    return _product_int_to_ext.get(internal, str(product_id))


def _normalize_products(raw_products: list) -> list:
    normalized = []
    for product in raw_products:
        external_id = str(product.get("id", "")).strip()
        if not external_id:
            continue
        internal_id = _assign_product_id(external_id)
        item = dict(product)
        item["id"] = internal_id
        item["external_id"] = external_id
        normalized.append(item)
    return normalized


def _denormalize_recommendations(items: list) -> list:
    output = []
    for item in items or []:
        row = dict(item)
        row["product_id"] = _to_external_product_id(item.get("product_id"))
        output.append(row)
    return output


def _denormalize_chat_result(result: dict) -> dict:
    output = dict(result or {})
    converted = []
    for item in output.get("results", []):
        row = dict(item)
        row["product_id"] = _to_external_product_id(item.get("product_id"))
        converted.append(row)
    output["results"] = converted
    return output


def _denormalize_vector_results(results: list) -> list:
    output = []
    for item in results or []:
        row = dict(item)
        if "product_id" in row:
            row["product_id"] = _to_external_product_id(row["product_id"])
        output.append(row)
    return output


def fetch_products() -> list:
    try:
        resp = requests.get(f"{PRODUCT_SERVICE_URL}/api/products/", timeout=5)
        if resp.status_code == 200:
            data = resp.json()
            raw_products = data if isinstance(data, list) else data.get("results", [])
            return _normalize_products(raw_products)
    except Exception as exc:
        logger.warning("Cannot reach product-service: %s", exc)
    return []


def _prepare_products_for_chat() -> list:
    products = fetch_products()
    if products:
        # Keep chat cache normalized via sync to avoid rendering raw nested objects.
        kb_graph.sync_products(products)
    return products


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _tail_train_log(max_lines: int = 40) -> list[str]:
    if not TRAIN_LOG_FILE.exists():
        return []
    try:
        lines = TRAIN_LOG_FILE.read_text(encoding="utf-8", errors="ignore").splitlines()
        return lines[-max_lines:]
    except Exception:
        return []


def _refresh_train_state() -> None:
    global _train_process, _train_log_handle, _train_state, _train_finished_at, _train_last_returncode
    if _train_process is None:
        return
    returncode = _train_process.poll()
    if returncode is None:
        return
    _train_last_returncode = returncode
    _train_finished_at = _now_iso()
    _train_state = "completed" if returncode == 0 else "failed"
    _train_process = None
    if _train_log_handle is not None:
        try:
            _train_log_handle.close()
        except Exception:
            pass
        _train_log_handle = None


def _train_status_payload() -> dict:
    _refresh_train_state()
    running = _train_process is not None
    return {
        "status": "processing" if running else _train_state,
        "running": running,
        "started_at": _train_started_at,
        "finished_at": _train_finished_at,
        "return_code": _train_last_returncode,
        "log_file": str(TRAIN_LOG_FILE),
        "log_tail": _tail_train_log(),
    }


def _recommend_payload(user_id: Optional[str], query: str, top_k: int) -> dict:
    products = fetch_products()
    internal_user_id = _to_internal_user_id(user_id) if user_id else None
    bundle = get_recommendation_bundle(internal_user_id, query, top_k, products)
    recs = _denormalize_recommendations(bundle.get("recommendations", []))
    return {
        "user_id": user_id,
        "internal_user_id": internal_user_id,
        "recommendations": recs,
        "weights": bundle.get("weights", {}),
        "context": bundle.get("context", "new_user"),
    }


def _chat_payload(request: ChatbotRequest) -> dict:
    def _safe_text(value) -> str:
        if value is None:
            return ""
        if isinstance(value, dict):
            return str(value.get("name") or value.get("title") or value.get("slug") or "")
        if isinstance(value, list):
            return ", ".join(str(v) for v in value if v is not None)
        return str(value)

    _prepare_products_for_chat()
    internal_user_id = _to_internal_user_id(request.user_id) if request.user_id else None
    result = kb_graph.chat_query(internal_user_id, request.message, request.top_k)
    result = _denormalize_chat_result(result)

    items = result.get("results", [])
    interests = result.get("user_interests", [])
    if not items:
        answer = "Xin loi, toi chua tim duoc san pham phu hop. Ban mo ta chi tiet hon nhe."
    else:
        ctx = f" (so thich: {', '.join(interests[:3])})" if interests else ""
        lines = "\n".join(
            f"  - {_safe_text(r.get('name', ''))} | {float(r.get('price', 0)):,.0f} VND | {_safe_text(r.get('category', ''))}"
            for r in items
        )
        answer = f"Dua tren yeu cau \"{request.message}\"{ctx}, toi goi y:\n{lines}"

    return {
        "message": request.message,
        "answer": answer,
        "recommendations": [r.get("product_id") for r in items],
        "details": items,
        "user_interests": interests,
    }


@asynccontextmanager
async def lifespan(app: FastAPI):
    _load_id_maps()
    products = fetch_products()
    if products:
        kb_graph.sync_products(products)
        logger.info(
            "KB graph startup sync: %d products (%s)",
            len(products),
            "neo4j" if kb_graph.connected else "in-memory",
        )
    yield
    kb_graph.close()


app = FastAPI(
    title="AI Service",
    description="Hybrid recommendation and chatbot service",
    version="2.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
@app.get("/api/ai/health/")
@app.get("/api/v1/ai/health/")
def health():
    return {"status": "ok", "service": "ai-service"}


@app.get("/api/ai/")
@app.get("/api/v1/ai/")
def ai_root():
    return {"service": "ai-service", "status": "ok"}


@app.post("/api/ai/data/sync-real/")
@app.post("/api/v1/ai/data/sync-real/")
def sync_real_data():
    from .data_export import export_real_data

    try:
        result = export_real_data()
        _load_id_maps(force=True)
        products = fetch_products()
        if products:
            kb_graph.sync_products(products)
        return {
            "status": "success",
            "message": "Real service data exported to AI CSV files",
            **result,
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Cannot sync real data: {exc}") from exc


@app.post("/behavior")
@app.post("/api/ai/behavior/")
@app.post("/api/v1/ai/behavior/")
def record_behavior(event: BehaviorEvent):
    internal_user_id = _to_internal_user_id(event.user_id)
    internal_product_id = _to_internal_product_id(event.product_id)
    if internal_user_id is None or internal_product_id is None:
        raise HTTPException(status_code=400, detail="user_id and product_id are required")

    save_behavior(internal_user_id, internal_product_id, event.action)
    return {"message": "Behavior recorded", "event": event.model_dump()}


@app.get("/recommend")
@app.get("/api/ai/recommend/")
@app.get("/api/v1/ai/recommend/")
def recommend(
    user_id: Optional[str] = Query(None, description="User UUID"),
    query: str = Query("", description="Search context"),
    top_k: int = Query(5, description="Number of results"),
):
    payload = _recommend_payload(user_id, query, top_k)
    return {
        "user_id": payload["user_id"],
        "query": query,
        "top_k": top_k,
        "recommendations": payload["recommendations"],
        "weights": payload["weights"],
        "context": payload["context"],
    }


@app.get("/ai/recommend/")
@app.get("/api/v1/ai/recommendations/")
def recommend_v2(
    user_id: Optional[str] = Query(None, description="User UUID"),
    limit: int = Query(8, description="Number of results"),
):
    payload = _recommend_payload(user_id, "", limit)
    return {
        "recommendations": payload["recommendations"],
        "weights": payload["weights"],
        "context": payload["context"],
    }


@app.post("/chatbot")
@app.post("/ai/chatbot/")
@app.post("/api/ai/chatbot")
@app.post("/api/ai/chatbot/")
@app.post("/api/v1/ai/chatbot/")
def chatbot(request: ChatbotRequest):
    return _chat_payload(request)


@app.get("/graph/similar/{product_id}")
@app.get("/api/v1/ai/graph/similar/{product_id}")
def similar_products(
    product_id: str,
    top_k: int = Query(5, description="Number of similar products"),
):
    internal_product_id = _to_internal_product_id(product_id)
    if internal_product_id is None:
        raise HTTPException(status_code=404, detail="Product not found")

    scores = kb_graph.get_similar_products(internal_product_id, top_k)
    return {
        "product_id": str(product_id),
        "similar": {_to_external_product_id(pid): score for pid, score in scores.items()},
    }


@app.get("/graph/interests/{user_id}")
@app.get("/api/v1/ai/graph/interests/{user_id}")
def user_interests(user_id: str):
    internal_user_id = _to_internal_user_id(user_id)
    if internal_user_id is None:
        raise HTTPException(status_code=404, detail="User not found")
    return {
        "user_id": str(user_id),
        "interests": kb_graph.get_user_interests(internal_user_id),
    }


@app.get("/ai/search/vector/")
@app.get("/api/v1/ai/search/vector/")
def vector_search_v2(query: str, top_k: int = 5):
    from .vector_store import VectorStore

    vector_store = VectorStore()
    products = fetch_products()
    vector_store.add_products(products)
    return {"query": query, "results": _denormalize_vector_results(vector_store.search(query, top_k))}


@app.post("/ai/lstm/train/")
@app.post("/api/v1/ai/lstm/train/")
def train_lstm():
    global _train_process, _train_log_handle, _train_state, _train_started_at, _train_finished_at, _train_last_returncode
    with _train_lock:
        _refresh_train_state()
        if _train_process is not None:
            return {
                "message": "LSTM training is already running",
                **_train_status_payload(),
            }

        try:
            _train_log_handle = open(TRAIN_LOG_FILE, "w", encoding="utf-8")
            _train_log_handle.write(f"[{_now_iso()}] Start training job\n")
            _train_log_handle.flush()

            _train_process = subprocess.Popen(
                [sys.executable, "-m", "training.train_evaluate"],
                cwd=str(SERVICE_ROOT),
                stdout=_train_log_handle,
                stderr=subprocess.STDOUT,
                env={**os.environ, "PYTHONUNBUFFERED": "1"},
            )
            _train_state = "processing"
            _train_started_at = _now_iso()
            _train_finished_at = None
            _train_last_returncode = None
        except Exception as exc:
            if _train_log_handle is not None:
                try:
                    _train_log_handle.close()
                except Exception:
                    pass
                _train_log_handle = None
            _train_process = None
            _train_state = "failed"
            _train_finished_at = _now_iso()
            _train_last_returncode = -1
            raise HTTPException(status_code=500, detail=f"Cannot start LSTM training: {exc}") from exc

        return {
            "message": "LSTM training pipeline started",
            "pid": _train_process.pid,
            **_train_status_payload(),
        }


@app.get("/ai/lstm/train/status/")
@app.get("/api/v1/ai/lstm/train/status/")
def train_lstm_status():
    with _train_lock:
        return _train_status_payload()


@app.get("/ai/stats/funnel/")
@app.get("/api/v1/ai/stats/funnel/")
def get_funnel_stats_v2():
    from .rag_engine import _cypher_funnel, _inmem_retrieve
    from .recommender import load_behaviors

    if kb_graph.connected:
        with kb_graph._driver.session() as session:
            rows = session.run(_cypher_funnel())
            data = [dict(row) for row in rows]
    else:
        behaviors = load_behaviors()
        data = _inmem_retrieve("funnel", "", None, kb_graph._products, behaviors)
    return {"funnel": data, "conversion_rate": 0.15}


@app.get("/graph/funnel")
def get_funnel():
    from .rag_engine import _cypher_funnel, _inmem_retrieve
    from .recommender import load_behaviors

    if kb_graph.connected:
        with kb_graph._driver.session() as session:
            rows = session.run(_cypher_funnel())
            data = [dict(row) for row in rows]
    else:
        behaviors = load_behaviors()
        data = _inmem_retrieve("funnel", "", None, kb_graph._products, behaviors)
    return {"funnel": data}


@app.get("/graph/stats")
def get_graph_stats():
    from .rag_engine import _cypher_stats, _inmem_retrieve
    from .recommender import load_behaviors

    if kb_graph.connected:
        with kb_graph._driver.session() as session:
            rows = session.run(_cypher_stats())
            data = [dict(row) for row in rows]
    else:
        behaviors = load_behaviors()
        data = _inmem_retrieve("stats", "", None, kb_graph._products, behaviors)
    return {"stats": data[0] if data else {}}


@app.get("/graph/categories")
def get_categories():
    from .rag_engine import _cypher_category, _inmem_retrieve
    from .recommender import load_behaviors

    if kb_graph.connected:
        with kb_graph._driver.session() as session:
            rows = session.run(_cypher_category())
            data = [dict(row) for row in rows]
    else:
        behaviors = load_behaviors()
        data = _inmem_retrieve("category", "", None, kb_graph._products, behaviors)
    return {"categories": data}


@app.post("/rag/chat")
def rag_chat(request: ChatbotRequest):
    from .rag_engine import (
        _inmem_retrieve,
        _neo4j_retrieve,
        detect_intent,
        extract_keyword,
        extract_user_ref,
        generate_response,
    )
    from .recommender import load_behaviors

    intent = detect_intent(request.message)
    keyword = extract_keyword(request.message)
    fallback_user_ref = str(_to_internal_user_id(request.user_id)) if request.user_id else None
    user_ref = extract_user_ref(request.message) or fallback_user_ref

    if kb_graph.connected:
        context = _neo4j_retrieve(kb_graph._driver, intent, keyword, user_ref)
    else:
        behaviors = load_behaviors()
        context = _inmem_retrieve(intent, keyword, user_ref, kb_graph._products, behaviors)

    answer = generate_response(intent, context, request.message, user_ref)
    return {"intent": intent, "answer": answer, "context_size": len(context)}


@app.get("/vector/search")
def vector_search(query: str = Query(..., min_length=1), top_k: int = 5):
    from .vector_store import vector_store

    results = vector_store.search(query, top_k)
    return {"query": query, "results": _denormalize_vector_results(results)}


@app.post("/vector/sync")
def vector_sync():
    products = fetch_products()
    if products:
        from .vector_store import vector_store

        vector_store.add_products(products)
        return {"status": "success", "synced": len(products)}
    return {"status": "error", "message": "No products found"}


@app.get("/recommend/sequential/{user_id}")
def recommend_seq(user_id: str, top_k: int = 5):
    from .recommender import _model_score

    internal_user_id = _to_internal_user_id(user_id)
    if internal_user_id is None:
        raise HTTPException(status_code=404, detail="User not found")

    products = fetch_products()
    scores = _model_score(internal_user_id, products)
    sorted_ids = sorted(scores, key=lambda key: -scores[key])[:top_k]
    return {
        "user_id": user_id,
        "recommendations": [_to_external_product_id(pid) for pid in sorted_ids],
    }
