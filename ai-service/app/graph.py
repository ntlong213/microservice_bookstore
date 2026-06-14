"""
Knowledge Base Graph (KB_Graph) â€” Neo4j backend with in-memory fallback.

Schema
â”€â”€â”€â”€â”€â”€
Nodes  : User {id, username}
         Product {id, name, product_type, category, price, tags, brand_or_author, description}
         Category {name, product_type}

Edges  : (User)  -[:VIEW|CLICK|ADD_TO_CART|PURCHASE|WISHLIST|COMPARE|REVIEW|SHARE]-> (Product)
         (User)  -[:INTERESTED_IN {weight}]->  (Category)
         (Product)-[:BELONGS_TO]->              (Category)
         (Product)-[:SIMILAR_TO  {weight, reason}]->(Product)

RAG engine
â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
TF-IDF (1-gram + 2-gram) over product documents, stored in-memory.
rag_search() returns cosine-similarity scores against a query string.
chat_query() blends RAG + graph scores and builds a chatbot-ready context.
"""
import logging
import os
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import normalize

logger = logging.getLogger(__name__)

NEO4J_URI      = os.environ.get("NEO4J_URI",      "bolt://neo4j:7687")
NEO4J_USER     = os.environ.get("NEO4J_USER",     "neo4j")
NEO4J_PASSWORD = os.environ.get("NEO4J_PASSWORD", "ecom123")


def _fold_text(value: str) -> str:
    """Lowercase and remove Vietnamese accents for robust query matching."""
    text = str(value or "").lower()
    text = unicodedata.normalize("NFD", text)
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    return text.replace("đ", "d")

ACTION_WEIGHT = {
    "view": 1.0, "click": 1.5, "add_to_cart": 2.0, "purchase": 3.0,
    "wishlist": 1.2, "compare": 1.3, "review": 2.5, "share": 1.1,
}


class KBGraph:
    """
    Knowledge Base Graph with Neo4j + in-memory fallback + TF-IDF RAG engine.
    All public methods are safe to call regardless of Neo4j connectivity.
    """

    def __init__(self):
        self._driver    = None
        self._connected = False

        # â”€â”€ In-memory structures â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
        self._user_product: dict[tuple, float] = defaultdict(float)
        self._similar:      dict[int, set]     = defaultdict(set)
        self._products:     dict[int, dict]    = {}
        self._categories:   dict[str, list]    = defaultdict(list)

        # â”€â”€ RAG engine â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
        self._vectorizer   = TfidfVectorizer(max_features=1000, ngram_range=(1, 2))
        self._tfidf_matrix = None
        self._rag_pids:    list[int] = []
        self._rag_fitted   = False

        self._connect()

    # â”€â”€ Connection â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

    def _connect(self):
        try:
            from neo4j import GraphDatabase
            self._driver = GraphDatabase.driver(
                NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD)
            )
            self._driver.verify_connectivity()
            self._connected = True
            self._init_schema()
            logger.info("KB_Graph connected to Neo4j: %s", NEO4J_URI)
        except Exception as exc:
            logger.warning("Neo4j unavailable (%s) â€” in-memory fallback active", exc)
            self._connected = False

    def _init_schema(self):
        """Idempotent constraints + indexes."""
        stmts = [
            "CREATE CONSTRAINT user_id     IF NOT EXISTS FOR (u:User)     REQUIRE u.id   IS UNIQUE",
            "CREATE CONSTRAINT product_id  IF NOT EXISTS FOR (p:Product)  REQUIRE p.id   IS UNIQUE",
            "CREATE CONSTRAINT category_nm IF NOT EXISTS FOR (c:Category) REQUIRE c.name IS UNIQUE",
            "CREATE INDEX product_type     IF NOT EXISTS FOR (p:Product)  ON (p.product_type)",
        ]
        with self._driver.session() as s:
            for stmt in stmts:
                try:
                    s.run(stmt)
                except Exception:
                    pass

    @property
    def connected(self) -> bool:
        return self._connected

    # â”€â”€ Product Sync â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

    def sync_products(self, products: list):
        """
        Upsert all products â†’ Category nodes â†’ BELONGS_TO edges
        â†’ SIMILAR_TO edges (same-category) â†’ rebuild RAG index.
        """
        cat_map: dict[str, list] = defaultdict(list)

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
                return ", ".join(str(v) for v in value if v is not None)
            return str(value)

        for p in products:
            pid      = int(p["id"])
            name     = p.get("name", "")
            ptype    = _text_value(p.get("product_type") or p.get("discriminator") or "unknown")
            category = _text_value(p.get("category_name") or p.get("category") or "unknown")
            price    = float(p.get("price", 0))
            tags     = _text_value(p.get("tags", ""))
            desc     = p.get("description", "")
            brand    = _text_value(p.get("brand") or p.get("author") or p.get("brand_or_author") or "")

            self._products[pid] = {
                "id": pid, "name": name, "product_type": ptype,
                "category": category, "price": price,
                "tags": tags, "description": desc, "brand_or_author": brand,
            }
            cat_map[category].append(pid)
            if pid not in self._categories[category]:
                self._categories[category].append(pid)

            if self._connected:
                with self._driver.session() as s:
                    s.run(
                        "MERGE (c:Category {name: $cat}) SET c.product_type = $pt",
                        cat=category, pt=ptype,
                    )
                    s.run(
                        "MERGE (p:Product {id: $id}) "
                        "SET p.name=$name, p.product_type=$pt, p.category=$cat, "
                        "    p.price=$price, p.tags=$tags, p.description=$desc, "
                        "    p.brand_or_author=$brand "
                        "WITH p "
                        "MATCH (c:Category {name: $cat}) "
                        "MERGE (p)-[:BELONGS_TO]->(c)",
                        id=pid, name=name, pt=ptype, cat=category,
                        price=price, tags=tags, desc=desc, brand=brand,
                    )

        self._build_similarity_edges(products)
        self.build_rag_index(products)
        
        # Keep startup light. The vector index is built lazily by vector/search
        # endpoints instead of importing SentenceTransformer during app startup.

        logger.info("KB_Graph synced: %d products", len(products))

    def _build_similarity_edges(self, products: list):
        """SIMILAR_TO edges between products in the same category."""
        def _category_name(raw) -> str:
            if isinstance(raw, dict):
                return str(raw.get("name") or raw.get("slug") or "unknown")
            return str(raw or "unknown")

        cat_map: dict[str, list] = defaultdict(list)
        for p in products:
            cat = _category_name(p.get("category_name") or p.get("category"))
            cat_map[cat].append(int(p["id"]))

        for cat, pids in cat_map.items():
            for i, a in enumerate(pids):
                for b in pids[i + 1:]:
                    self._similar[a].add(b)
                    self._similar[b].add(a)
                    if self._connected:
                        with self._driver.session() as s:
                            s.run(
                                "MATCH (a:Product {id:$a}),(b:Product {id:$b}) "
                                "MERGE (a)-[r:SIMILAR_TO]->(b) SET r.weight=0.8, r.reason='same_category' "
                                "MERGE (b)-[r2:SIMILAR_TO]->(a) SET r2.weight=0.8, r2.reason='same_category'",
                                a=a, b=b,
                            )

    # â”€â”€ Behavior Recording â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

    def record_behavior(self, user_id: int, product_id: int, action: str):
        weight = ACTION_WEIGHT.get(action, 1.0)
        self._user_product[(user_id, product_id)] += weight

        if self._connected:
            rel = action.upper()
            with self._driver.session() as s:
                s.run(
                    "MERGE (u:User {id: $uid}) "
                    "MERGE (p:Product {id: $pid}) "
                    f"MERGE (u)-[r:{rel}]->(p) "
                    "SET r.weight = coalesce(r.weight, 0) + $w, "
                    "    r.last_ts = timestamp()",
                    uid=user_id, pid=product_id, w=weight,
                )
                cat = self._products.get(product_id, {}).get("category")
                if cat:
                    s.run(
                        "MATCH (u:User {id:$uid}), (c:Category {name:$cat}) "
                        "MERGE (u)-[r:INTERESTED_IN]->(c) "
                        "SET r.weight = coalesce(r.weight, 0) + $w",
                        uid=user_id, cat=cat, w=weight,
                    )

    # â”€â”€ Graph Recommendations â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

    def get_graph_recommendations(self, user_id: int, top_k: int = 20) -> dict:
        """
        Collaborative filtering via KB_Graph:
        user interacted-with products â†’ SIMILAR_TO â†’ unseen products.
        Returns {product_id: normalised_score}.
        """
        if self._connected:
            return self._neo4j_recs(user_id, top_k)
        return self._inmem_recs(user_id)

    def _neo4j_recs(self, user_id: int, top_k: int) -> dict:
        cypher = """
            MATCH (u:User {id: $uid})-[r1]->(p1:Product)-[r2:SIMILAR_TO]->(p2:Product)
            WHERE NOT (u)-[]->(p2)
              AND type(r1) IN ['VIEW','CLICK','ADD_TO_CART','PURCHASE','WISHLIST','COMPARE']
            WITH p2, sum(coalesce(r1.weight,1.0) * coalesce(r2.weight,0.8)) AS score
            ORDER BY score DESC LIMIT $top_k
            RETURN p2.id AS product_id, score
        """
        with self._driver.session() as s:
            rows   = s.run(cypher, uid=user_id, top_k=top_k)
            scores = {rec["product_id"]: float(rec["score"]) for rec in rows}
        max_s = max(scores.values(), default=1.0) or 1.0
        return {k: v / max_s for k, v in scores.items()}

    def _inmem_recs(self, user_id: int) -> dict:
        interacted = {pid for (uid, pid) in self._user_product if uid == user_id}
        scores: dict[int, float] = defaultdict(float)
        for pid in interacted:
            uw = self._user_product[(user_id, pid)]
            for sim_pid in self._similar.get(pid, set()):
                if sim_pid not in interacted:
                    scores[sim_pid] += uw * 0.8
        max_s = max(scores.values(), default=1.0) or 1.0
        return {k: v / max_s for k, v in scores.items()}

    def get_similar_products(self, product_id: int, top_k: int = 10) -> dict:
        """Products similar to a given product via SIMILAR_TO edges."""
        if self._connected:
            with self._driver.session() as s:
                rows   = s.run(
                    "MATCH (:Product {id:$pid})-[r:SIMILAR_TO]->(p:Product) "
                    "RETURN p.id AS product_id, coalesce(r.weight,0.8) AS score "
                    "ORDER BY score DESC LIMIT $top_k",
                    pid=product_id, top_k=top_k,
                )
                scores = {rec["product_id"]: float(rec["score"]) for rec in rows}
            max_s = max(scores.values(), default=1.0) or 1.0
            return {k: v / max_s for k, v in scores.items()}
        sims = list(self._similar.get(product_id, set()))[:top_k]
        return {pid: 0.8 for pid in sims}

    def get_user_interests(self, user_id: int) -> list:
        """Top categories the user has interacted with."""
        if self._connected:
            with self._driver.session() as s:
                rows = s.run(
                    "MATCH (u:User {id:$uid})-[r:INTERESTED_IN]->(c:Category) "
                    "RETURN c.name AS cat ORDER BY r.weight DESC LIMIT 5",
                    uid=user_id,
                )
                return [rec["cat"] for rec in rows]
        # In-memory fallback
        cats: dict[str, float] = defaultdict(float)
        for (uid, pid), w in self._user_product.items():
            if uid == user_id:
                cat = self._products.get(pid, {}).get("category", "unknown")
                cats[cat] += w
        return sorted(cats, key=lambda c: -cats[c])[:5]

    # â”€â”€ RAG Engine â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

    def build_rag_index(self, products: list):
        """Build TF-IDF index from product documents."""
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
                return ", ".join(str(v) for v in value if v is not None)
            return str(value)

        docs, pids = [], []
        for p in products:
            text = " ".join(filter(None, [
                _text_value(p.get("name", "")),
                _text_value(p.get("description", "")),
                _text_value(p.get("tags", "")),
                _text_value(p.get("brand") or p.get("author") or p.get("brand_or_author") or ""),
                _text_value(p.get("category_name") or p.get("category") or ""),
                _text_value(p.get("product_type") or p.get("discriminator") or ""),
            ]))
            docs.append(_fold_text(text))
            pids.append(int(p["id"]))

        if not docs:
            return
        try:
            matrix           = self._vectorizer.fit_transform(docs).toarray().astype("float32")
            self._tfidf_matrix = normalize(matrix)
            self._rag_pids   = pids
            self._rag_fitted = True
        except Exception as e:
            logger.warning("RAG index build failed: %s", e)

    def rag_search(self, query: str, top_k: int = 10) -> dict:
        """Return {product_id: cosine_similarity} for a query string."""
        if not self._rag_fitted or self._tfidf_matrix is None or not query:
            return {}
        try:
            q   = self._vectorizer.transform([_fold_text(query)]).toarray().astype("float32")
            q   = normalize(q)
            sim = cosine_similarity(q, self._tfidf_matrix)[0]
            idx = np.argsort(sim)[::-1][:top_k]
            return {self._rag_pids[i]: float(sim[i]) for i in idx if sim[i] > 0}
        except Exception as e:
            logger.warning("RAG search failed: %s", e)
            return {}

    # â”€â”€ Chat / RAG Query â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
    def _parse_query_constraints(self, query: str) -> dict:
        q = _fold_text(query)
        categories = set()
        product_types = set()
        required_terms = set()

        if any(k in q for k in ("giay", "giày", "sneaker", "chay bo", "chạy bộ", "running")):
            categories.update({"giày dép", "thoi trang", "thời trang", "shoe", "shoes", "sneaker", "running"})
            product_types.add("fashion")
            required_terms.update({"giay", "giày", "shoe", "shoes", "sneaker", "running", "chay bo", "chạy bộ"})
        if any(k in q for k in ("ao", "áo", "quan", "quần", "thoi trang", "thời trang")):
            product_types.add("fashion")
        if any(k in q for k in ("laptop", "macbook", "notebook", "ultrabook")):
            categories.add("laptop & pc")
            product_types.update({"electronics", "electronic"})
            required_terms.update({"laptop", "macbook", "notebook", "ultrabook"})
        if any(k in q for k in ("dien thoai", "điện thoại", "phone", "smartphone")):
            categories.update({"điện thoại", "dien thoai", "phone", "smartphone"})
            product_types.update({"electronics", "electronic"})
            required_terms.update({"dien thoai", "điện thoại", "phone", "smartphone", "iphone", "samsung", "galaxy"})
        if any(k in q for k in ("sach", "sách", "truyen", "truyện", "book", "lap trinh", "lập trình", "programming")):
            categories.update({"sach", "sách", "tieu thuyet", "tiểu thuyết", "lap trinh", "lập trình", "programming"})
            product_types.add("book")
            if any(k in q for k in ("lap trinh", "lập trình", "programming")):
                required_terms.update({"lap trinh", "lập trình", "programming", "software", "code", "computer", "algorithm"})

        max_price = None
        vnd_match = re.search(
            r"(\d+(?:[\.,]\d+)*)\s*(k|nghin|ngan|tr|trieu|m|vnd|d|dong)",
            q,
        )
        if vnd_match:
            raw_amount = vnd_match.group(1)
            unit = vnd_match.group(2)
            if unit in {"vnd", "d", "dong"}:
                amount = float(raw_amount.replace(".", "").replace(",", ""))
            else:
                amount = float(raw_amount.replace(",", "."))
            if unit in {"k", "nghin", "ngan"}:
                max_price = amount * 1000.0
            elif unit in {"tr", "trieu", "m"}:
                max_price = amount * 1_000_000.0
            else:
                max_price = amount

        return {
            "categories": categories,
            "product_types": product_types,
            "required_terms": required_terms,
            "max_price": max_price,
        }

    def _match_constraints(self, product: dict, constraints: dict) -> bool:
        if not constraints:
            return True

        cat = _fold_text(product.get("category", ""))
        ptype = _fold_text(product.get("product_type", ""))
        name = _fold_text(product.get("name", ""))
        tags = _fold_text(product.get("tags", ""))
        desc = _fold_text(product.get("description", ""))
        searchable = " ".join([cat, ptype, name, tags, desc])
        categories = {_fold_text(c) for c in (constraints.get("categories") or set())}
        product_types = {_fold_text(pt) for pt in (constraints.get("product_types") or set())}
        required_terms = {_fold_text(term) for term in (constraints.get("required_terms") or set())}
        max_price = constraints.get("max_price")

        if required_terms and not any(term in searchable for term in required_terms):
            return False

        category_match = (not categories) or any((c in cat) or (c in name) or (c in tags) for c in categories)
        type_match = (not product_types) or any((ptype == pt) or (pt in ptype) or (ptype in pt) for pt in product_types)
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
    def chat_query(self, user_id: int | None, query: str, top_k: int = 5) -> dict:
        """
        Chat ranking pipeline:
        1) Semantic embedding retrieval (SentenceTransformer via vector_store)
        2) TF-IDF fallback signal
        3) Graph personalization signal
        4) Cross-encoder reranker on short candidate list
        """
        from .reranker import semantic_reranker
        from .vector_store import vector_store

        constraints = self._parse_query_constraints(query)
        interests = self.get_user_interests(user_id) if user_id else []

        semantic_hits = (
            vector_store.search(query, top_k=max(top_k * 12, 12))
            if query and vector_store.is_semantic_ready()
            else []
        )
        rag_hits = self.rag_search(query, top_k * 10)
        graph_rec = self.get_graph_recommendations(user_id, top_k * 8) if user_id else {}

        sem_raw = {int(x.get("product_id")): float(x.get("score", 0.0)) for x in semantic_hits if x.get("product_id")}
        max_sem = max(sem_raw.values(), default=0.0)
        sem_scores = {pid: (s / max_sem if max_sem > 0 else 0.0) for pid, s in sem_raw.items()}

        combined: dict[int, float] = defaultdict(float)
        for pid, s in sem_scores.items():
            combined[pid] += 0.65 * s
        for pid, s in rag_hits.items():
            combined[pid] += 0.10 * float(s)
        for pid, s in graph_rec.items():
            combined[pid] += 0.25 * float(s)

        # Apply constraint filter + small boost to matching items.
        for pid in list(combined.keys()):
            p = self._products.get(pid, {})
            if not p:
                continue
            if self._match_constraints(p, constraints):
                combined[pid] += 0.12
            else:
                combined[pid] = 0.0

        ranked = [k for k in sorted(combined, key=lambda k: -combined[k]) if combined[k] > 0]
        candidate_ids = ranked[: max(top_k * 5, 15)]

        # Lexical fallback to ensure category-fit candidates exist.
        if len(candidate_ids) < top_k and query:
            q = _fold_text(query)
            for pid, p in self._products.items():
                if pid in candidate_ids:
                    continue
                text = " ".join(
                    [
                        _fold_text(p.get("name", "")),
                        _fold_text(p.get("category", "")),
                        _fold_text(p.get("product_type", "")),
                        _fold_text(p.get("tags", "")),
                    ]
                )
                if (q in text or any(tok in text for tok in q.split() if len(tok) >= 3)) and self._match_constraints(p, constraints):
                    candidate_ids.append(pid)
                    if len(candidate_ids) >= max(top_k * 5, 15):
                        break

        candidates = []
        for pid in candidate_ids:
            p = self._products.get(pid, {})
            if not p:
                continue
            candidates.append(
                {
                    "product_id": pid,
                    "name": p.get("name", ""),
                    "category": p.get("category", ""),
                    "product_type": p.get("product_type", ""),
                    "price": p.get("price", 0),
                    "tags": p.get("tags", ""),
                    "description": p.get("description", ""),
                    "score": round(combined.get(pid, 0.0), 6),
                }
            )

        reranked = semantic_reranker.rerank(query, candidates, top_k=top_k)
        items = []
        for row in reranked:
            items.append(
                {
                    "product_id": row.get("product_id"),
                    "name": row.get("name", ""),
                    "category": row.get("category", ""),
                    "product_type": row.get("product_type", ""),
                    "price": row.get("price", 0),
                    "tags": row.get("tags", ""),
                    "score": round(float(row.get("final_score", row.get("score", 0.0))), 4),
                    "rerank_score": round(float(row.get("rerank_score", 0.0)), 4),
                }
            )

        return {
            "query": query,
            "user_interests": interests,
            "results": items,
        }
    def close(self):
        if self._driver:
            self._driver.close()


# â”€â”€ Module-level singleton â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
kb_graph = KBGraph()

