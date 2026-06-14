"""Export real service data into AI-service CSV datasets.

The production services use UUIDs, while the sequential recommender and graph
code use compact integer ids. This module keeps a stable UUID -> integer map
so retraining and runtime recommendations refer to the same products/users.
"""
import csv
import json
import os
from pathlib import Path
from typing import Any

import requests

DATA_DIR = Path(__file__).parent / "data"
MAPPING_FILE = DATA_DIR / "id_mapping.json"
PRODUCTS_FILE = DATA_DIR / "products_catalog.csv"
USERS_FILE = DATA_DIR / "users_catalog.csv"
BEHAVIORS_FILE = DATA_DIR / "user_behaviors.csv"

PRODUCT_SERVICE_URL = os.environ.get("PRODUCT_SERVICE_URL", "http://product-service:8000")
ORDER_SERVICE_URL = os.environ.get("ORDER_SERVICE_URL", "http://order-service:8000")


def _load_mapping() -> dict[str, dict[str, int]]:
    if not MAPPING_FILE.exists():
        return {"products": {}, "users": {}}
    try:
        data = json.loads(MAPPING_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {"products": {}, "users": {}}
    return {
        "products": {str(k): int(v) for k, v in data.get("products", {}).items()},
        "users": {str(k): int(v) for k, v in data.get("users", {}).items()},
    }


def _save_mapping(mapping: dict[str, dict[str, int]]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    payload = {
        "products": dict(sorted(mapping.get("products", {}).items(), key=lambda item: item[1])),
        "users": dict(sorted(mapping.get("users", {}).items(), key=lambda item: item[1])),
    }
    MAPPING_FILE.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _assign_id(mapping: dict[str, int], external_id: str) -> int:
    external_id = str(external_id).strip()
    if external_id in mapping:
        return mapping[external_id]
    next_id = max(mapping.values(), default=0) + 1
    mapping[external_id] = next_id
    return next_id


def _fetch_json(url: str) -> Any:
    response = requests.get(url, timeout=15)
    response.raise_for_status()
    return response.json()


def _text_value(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, dict):
        for key in ("name", "title", "slug", "id"):
            if value.get(key):
                return str(value[key])
        return ""
    if isinstance(value, list):
        return ", ".join(str(v) for v in value if v is not None)
    return str(value)


def _product_type(product: dict[str, Any]) -> str:
    raw = _text_value(product.get("product_type") or product.get("discriminator"))
    if raw == "electronic":
        return "electronics"
    return raw or "product"


def _brand_or_author(product: dict[str, Any]) -> str:
    brand = _text_value(product.get("brand") or product.get("brand_or_author"))
    author = _text_value(product.get("author"))
    return brand or author


def _normalise_products(
    raw_products: list[dict[str, Any]],
    product_map: dict[str, int],
) -> list[dict[str, Any]]:
    rows = []
    for product in sorted(raw_products, key=lambda p: str(p.get("id", ""))):
        external_id = str(product.get("id", "")).strip()
        if not external_id:
            continue
        internal_id = _assign_id(product_map, external_id)
        rows.append({
            "product_id": internal_id,
            "external_product_id": external_id,
            "name": product.get("name") or "",
            "product_type": _product_type(product),
            "category": _text_value(product.get("category") or product.get("category_name")),
            "price": product.get("price") or 0,
            "tags": product.get("tags") or "",
            "brand_or_author": _brand_or_author(product),
            "description": product.get("description") or "",
        })
    return rows


def _normalise_behaviors(
    raw_events: list[dict[str, Any]],
    product_map: dict[str, int],
    user_map: dict[str, int],
) -> list[dict[str, Any]]:
    rows = []
    for index, event in enumerate(raw_events, start=1):
        external_product_id = str(event.get("product_id", "")).strip()
        external_user_id = str(event.get("user_id", "")).strip()
        if not external_product_id or not external_user_id:
            continue
        if external_product_id not in product_map:
            continue

        rows.append({
            "user_id": _assign_id(user_map, external_user_id),
            "product_id": product_map[external_product_id],
            "action": event.get("action") or "purchase",
            "timestamp": int(event.get("timestamp") or 0),
            "session_id": event.get("session_id") or event.get("order_id") or index,
            "external_user_id": external_user_id,
            "external_product_id": external_product_id,
        })
    rows.sort(key=lambda row: (row["user_id"], row["timestamp"], row["product_id"]))
    return rows


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def _write_users(user_map: dict[str, int]) -> None:
    rows = [
        {
            "user_id": internal_id,
            "external_user_id": external_id,
            "username": f"user_{internal_id}",
        }
        for external_id, internal_id in sorted(user_map.items(), key=lambda item: item[1])
    ]
    _write_csv(USERS_FILE, ["user_id", "external_user_id", "username"], rows)


def export_real_data() -> dict[str, Any]:
    """Fetch current service data and overwrite the active AI CSV files."""
    mapping = _load_mapping()

    products_payload = _fetch_json(f"{PRODUCT_SERVICE_URL}/api/products/")
    raw_products = products_payload if isinstance(products_payload, list) else products_payload.get("results", [])
    product_rows = _normalise_products(raw_products, mapping["products"])
    _write_csv(
        PRODUCTS_FILE,
        [
            "product_id",
            "external_product_id",
            "name",
            "product_type",
            "category",
            "price",
            "tags",
            "brand_or_author",
            "description",
        ],
        product_rows,
    )

    behavior_payload = _fetch_json(f"{ORDER_SERVICE_URL}/api/orders/export/behaviors/")
    raw_events = behavior_payload.get("events", []) if isinstance(behavior_payload, dict) else []
    behavior_rows = _normalise_behaviors(raw_events, mapping["products"], mapping["users"])
    _write_csv(
        BEHAVIORS_FILE,
        [
            "user_id",
            "product_id",
            "action",
            "timestamp",
            "session_id",
            "external_user_id",
            "external_product_id",
        ],
        behavior_rows,
    )
    _write_users(mapping["users"])
    _save_mapping(mapping)

    return {
        "products_file": str(PRODUCTS_FILE),
        "users_file": str(USERS_FILE),
        "behaviors_file": str(BEHAVIORS_FILE),
        "mapping_file": str(MAPPING_FILE),
        "products": len(product_rows),
        "behavior_events": len(behavior_rows),
        "users": len(mapping["users"]),
        "sources": {
            "products": f"{PRODUCT_SERVICE_URL}/api/products/",
            "behaviors": f"{ORDER_SERVICE_URL}/api/orders/export/behaviors/",
        },
    }


if __name__ == "__main__":
    print(json.dumps(export_real_data(), ensure_ascii=False, indent=2))
