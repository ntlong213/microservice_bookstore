"""
Bulk import all datasets into Neo4j KB_Graph.

Steps:
  1. Import products_catalog.csv  → Product + Category nodes + SIMILAR_TO edges
  2. Import user_behaviors.csv    → User nodes + behavior edges

Run:
  python import_to_neo4j.py
  (from ai-service/ root, with Neo4j running and NEO4J_* env vars set)
"""
import csv
import sys
from pathlib import Path

DATA_DIR = Path(__file__).parent / "app" / "data"


def load_products():
    path = DATA_DIR / "products_catalog.csv"
    if not path.exists():
        print(f"ERROR: {path} not found. Run 'python -m training.generate_datasets' first.")
        sys.exit(1)
    products = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            products.append({
                "id":             int(row["product_id"]),
                "name":           row["name"],
                "product_type":   row["product_type"],
                "category_name":  row["category"],
                "price":          float(row["price"]),
                "tags":           row["tags"],
                "description":    "",
                "brand_or_author": row["brand_or_author"],
            })
    return products


def load_behaviors():
    path = DATA_DIR / "user_behaviors.csv"
    if not path.exists():
        print(f"ERROR: {path} not found.")
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def main():
    from app.graph import kb_graph

    if not kb_graph.connected:
        print("ERROR: Neo4j not connected.")
        print("Set NEO4J_URI / NEO4J_USER / NEO4J_PASSWORD and ensure Neo4j is running.")
        sys.exit(1)

    print("=" * 50)
    print("  Importing datasets into Neo4j KB_Graph")
    print("=" * 50)

    # ── 1. Products ────────────────────────────────────────────────
    print("\n[1/2] Products ...")
    products = load_products()
    kb_graph.sync_products(products)
    print(f"  Imported {len(products)} products + categories + SIMILAR_TO edges")

    # ── 2. Behaviors ───────────────────────────────────────────────
    print("\n[2/2] User behaviors ...")
    behaviors = load_behaviors()
    chunk_size = 500
    for i, row in enumerate(behaviors):
        kb_graph.record_behavior(
            int(row["user_id"]),
            int(row["product_id"]),
            row["action"],
        )
        if (i + 1) % chunk_size == 0:
            print(f"  {i+1:,} / {len(behaviors):,} events ...")
    print(f"  Imported {len(behaviors):,} behavior events")

    # ── Verify ─────────────────────────────────────────────────────
    if kb_graph.connected:
        with kb_graph._driver.session() as s:
            users    = s.run("MATCH (u:User)    RETURN count(u) AS n").single()["n"]
            prods    = s.run("MATCH (p:Product) RETURN count(p) AS n").single()["n"]
            cats     = s.run("MATCH (c:Category) RETURN count(c) AS n").single()["n"]
            edges    = s.run("MATCH ()-[r]->() RETURN count(r) AS n").single()["n"]
        print(f"\nNeo4j state:")
        print(f"  User nodes    : {users}")
        print(f"  Product nodes : {prods}")
        print(f"  Category nodes: {cats}")
        print(f"  Total edges   : {edges}")

    print("\nDone.")


if __name__ == "__main__":
    main()
