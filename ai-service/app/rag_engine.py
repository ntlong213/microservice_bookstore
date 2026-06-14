"""
RAG Engine â€” Intent Detection + Knowledge Graph Query + Response Generation.

Pipeline (3 bÆ°á»›c):
  BÆ°á»›c 1 â€” Intent Detection : Regex patterns phÃ¢n loáº¡i cÃ¢u há»i thÃ nh 9 loáº¡i intent.
  BÆ°á»›c 2 â€” Retrieve         : Sinh Cypher query tÆ°Æ¡ng á»©ng, truy váº¥n Neo4j / in-memory KB.
  BÆ°á»›c 3 â€” Generate         : Táº¡o cÃ¢u tráº£ lá»i tá»± nhiÃªn báº±ng tiáº¿ng Viá»‡t.

9 Intent types:
  product_search | recommend | user_info | product_info
  similar | category | funnel | stats | general
"""
import re
import logging
from collections import defaultdict
from typing import Optional

logger = logging.getLogger(__name__)

# â”€â”€ Intent Patterns â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

INTENT_PATTERNS: dict[str, list[str]] = {
    "product_search": [
        r"muá»‘n mua", r"tÃ¬m mua", r"cho xem", r"tÃ¬m kiáº¿m", r"tÃ¬m\s+\w+",
        r"search", r"find", r"cáº§n mua", r"cáº§n tÃ¬m", r"cÃ³ bÃ¡n",
        r"giÃ¡ bao nhiÃªu", r"laptop", r"Ä‘iá»‡n thoáº¡i", r"sÃ¡ch", r"Ã¡o", r"giÃ y",
    ],
    "recommend": [
        r"gá»£i Ã½", r"Ä‘á» xuáº¥t", r"nÃªn mua", r"nÃªn chá»n", r"recommend",
        r"suggest", r"what should", r"phÃ¹ há»£p vá»›i", r"thÃ­ch há»£p",
        r"phÃ¹ há»£p", r"suitable", r"best for",
    ],
    "user_info": [
        r"hÃ nh vi.*user", r"thÃ´ng tin.*user", r"user.*Ä‘Ã£", r"lá»‹ch sá»­.*user",
        r"user\s+\w+\s+(Ä‘Ã£|mua|xem)", r"behavior of user",
        r"what did user", r"profile.*user", r"há»“ sÆ¡ user",
    ],
    "product_info": [
        r"sáº£n pháº©m.*phá»• biáº¿n", r"bÃ¡n cháº¡y", r"hot nháº¥t", r"trending",
        r"popular", r"best seller", r"top sáº£n pháº©m", r"sáº£n pháº©m hot",
        r"nhiá»u ngÆ°á»i mua", r"Ä‘Æ°á»£c Æ°a chuá»™ng",
    ],
    "similar": [
        r"tÆ°Æ¡ng tá»±", r"giá»‘ng", r"similar", r"like this", r"sáº£n pháº©m khÃ¡c nhÆ°",
        r"alternatives", r"thay tháº¿", r"cÃ¹ng loáº¡i", r"cÃ¹ng danh má»¥c",
    ],
    "category": [
        r"danh má»¥c", r"category", r"loáº¡i sáº£n pháº©m", r"nhÃ³m hÃ ng",
        r"cÃ³ nhá»¯ng loáº¡i", r"phÃ¢n loáº¡i", r"list of categories", r"cÃ³ gÃ¬ trong",
    ],
    "funnel": [
        r"funnel", r"chuyá»ƒn Ä‘á»•i", r"conversion", r"tá»· lá»‡ mua", r"tá»· lá»‡ click",
        r"click rate", r"purchase rate", r"hÃ nh trÃ¬nh mua", r"customer journey",
        r"bao nhiÃªu.*mua", r"bao nhiÃªu.*click",
    ],
    "stats": [
        r"thá»‘ng kÃª", r"tá»•ng quan", r"statistics", r"overview", r"how many",
        r"bao nhiÃªu user", r"bao nhiÃªu sáº£n pháº©m", r"tá»•ng sá»‘", r"bÃ¡o cÃ¡o",
        r"report", r"summary", r"tÃ³m táº¯t",
    ],
    "general": [],  # default fallback
}


def detect_intent(question: str) -> str:
    """
    PhÃ¢n loáº¡i cÃ¢u há»i thÃ nh 1 trong 9 loáº¡i intent.
    Æ¯u tiÃªn intent theo thá»© tá»±: product_search > recommend > ... > general.
    """
    q_lower = question.lower()
    for intent, patterns in INTENT_PATTERNS.items():
        if intent == "general":
            continue
        for pat in patterns:
            if re.search(pat, q_lower):
                return intent
    return "general"


def extract_user_ref(question: str) -> Optional[str]:
    """TrÃ­ch xuáº¥t user ID hoáº·c username tá»« cÃ¢u há»i (e.g., 'user_b00001', 'user 5')."""
    match = re.search(
        r"\b(user_?[a-z]?\d+|user\s+\d+|ngÆ°á»i dÃ¹ng\s+\d+)\b",
        question, re.IGNORECASE,
    )
    if match:
        raw = match.group(0).replace(" ", "_").lower()
        # Normalize "user_5" â†’ "user_b00005" or just return the raw id
        num_match = re.search(r"\d+", raw)
        if num_match:
            return num_match.group(0)
    return None


def extract_keyword(question: str) -> str:
    """
    TrÃ­ch xuáº¥t tá»« khÃ³a sáº£n pháº©m tá»« cÃ¢u há»i.
    Bá» cÃ¡c stop words tiáº¿ng Viá»‡t phá»• biáº¿n.
    """
    stop = {
        "tÃ´i", "cáº§n", "muá»‘n", "mua", "tÃ¬m", "kiáº¿m", "cho", "xem", "giÃ¡",
        "bao", "nhiÃªu", "hÃ£y", "giÃºp", "tÆ° váº¥n", "vá»", "cÃ³", "bÃ¡n",
        "khÃ´ng", "vÃ ", "lÃ ", "cá»§a", "cÃ¡c", "nhá»¯ng", "má»™t", "sá»‘",
        "the", "a", "an", "find", "search", "show", "me", "want", "buy",
        "need", "cheap", "affordable",
    }
    words = re.sub(r"[^\w\s]", " ", question.lower()).split()
    keywords = [w for w in words if w not in stop and len(w) > 2]
    return " ".join(keywords[:5])


# â”€â”€ Cypher Query Templates â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def _cypher_product_search(keyword: str) -> str:
    kw = keyword.lower()
    return f"""
        MATCH (p:Product)
        WHERE toLower(p.name) CONTAINS '{kw}'
           OR toLower(p.category) CONTAINS '{kw}'
           OR toLower(p.tags) CONTAINS '{kw}'
           OR toLower(p.brand_or_author) CONTAINS '{kw}'
        RETURN p.id AS id, p.name AS name, p.price AS price,
               p.category AS category, p.brand_or_author AS brand
        ORDER BY p.price ASC
        LIMIT 10
    """


def _cypher_recommend(user_ref: Optional[str]) -> str:
    if user_ref:
        return f"""
            MATCH (u:User)-[r1]->(p1:Product)-[r2:SIMILAR_TO]->(p2:Product)
            WHERE u.id = toInteger('{user_ref}')
              AND type(r1) IN ['VIEW','CLICK','ADD_TO_CART','PURCHASE','WISHLIST','COMPARE']
              AND NOT (u)-[]->(p2)
            WITH p2, sum(coalesce(r1.weight, 1.0) * coalesce(r2.weight, 0.8)) AS sim_count
            ORDER BY sim_count DESC LIMIT 8
            MATCH (p2)-[:BELONGS_TO]->(c:Category)
            RETURN p2.id AS id, p2.name AS name, p2.price AS price,
                   c.name AS category, sim_count AS score
        """
    return """
        MATCH (:User)-[r]->(p:Product)
        WHERE type(r) IN ['PURCHASE','ADD_TO_CART','CLICK']
        WITH p, count(r) AS buyers
        ORDER BY buyers DESC LIMIT 8
        MATCH (p)-[:BELONGS_TO]->(c:Category)
        RETURN p.id AS id, p.name AS name, p.price AS price,
               c.name AS category, buyers AS score
    """


def _cypher_user_info(user_ref: str) -> str:
    return f"""
        MATCH (u:User)-[r]->(p:Product)
        WHERE u.id = toInteger('{user_ref}') OR u.username CONTAINS '{user_ref}'
        WITH u, type(r) AS action, count(r) AS cnt, collect(p.name)[..3] AS products
        RETURN u.id AS user_id, u.username AS username, u.type AS user_type,
               action, cnt, products
        ORDER BY cnt DESC
    """


def _cypher_product_info() -> str:
    return """
        MATCH (p:Product)<-[r]-(u:User)
        WHERE type(r) IN ['PURCHASE', 'ADD_TO_CART', 'VIEW']
        WITH p, count(DISTINCT u) AS unique_users, count(r) AS interactions
        ORDER BY interactions DESC LIMIT 10
        MATCH (p)-[:BELONGS_TO]->(c:Category)
        RETURN p.id AS id, p.name AS name, p.price AS price,
               c.name AS category, unique_users, interactions
    """


def _cypher_similar(keyword: str) -> str:
    kw = keyword.lower()
    return f"""
        MATCH (p:Product)-[:SIMILAR_TO]->(sim:Product)
        WHERE toLower(p.name) CONTAINS '{kw}'
        WITH sim, count(p) AS similarity_count
        ORDER BY similarity_count DESC LIMIT 8
        MATCH (sim)-[:BELONGS_TO]->(c:Category)
        RETURN sim.id AS id, sim.name AS name, sim.price AS price,
               c.name AS category, similarity_count AS score
    """


def _cypher_category() -> str:
    return """
        MATCH (c:Category)<-[:BELONGS_TO]-(p:Product)
        WITH c, count(p) AS product_count
        ORDER BY product_count DESC
        RETURN c.name AS category, c.product_type AS type, product_count
    """


def _cypher_funnel() -> str:
    return """
        MATCH ()-[r]->(:Product)
        WHERE type(r) IN ['VIEW','CLICK','ADD_TO_CART','PURCHASE',
                          'WISHLIST','COMPARE','REVIEW','SHARE']
        WITH type(r) AS action, count(r) AS cnt
        RETURN action, cnt
        ORDER BY cnt DESC
    """


def _cypher_stats() -> str:
    return """
        MATCH (u:User)   WITH count(u) AS users
        MATCH (p:Product) WITH users, count(p) AS products
        MATCH (c:Category) WITH users, products, count(c) AS categories
        MATCH ()-[r]->() WITH users, products, categories, count(r) AS edges
        RETURN users, products, categories, edges
    """


# â”€â”€ In-memory fallback retrieval â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def _inmem_retrieve(intent: str, keyword: str, user_ref: Optional[str],
                    products_cache: dict, behaviors_cache: list) -> list:
    """Retrieve results from in-memory cache when Neo4j is unavailable."""
    results = []

    if intent == "vector_search":
        from .vector_store import vector_store
        return vector_store.search(keyword, top_k=5)

    if intent in ("product_search", "general"):
        kw = keyword.lower()
        for pid, p in products_cache.items():
            name = (p.get("name") or "").lower()
            cat  = (p.get("category") or "").lower()
            tags = (p.get("tags") or "").lower()
            if kw and (kw in name or kw in cat or kw in tags):
                results.append({
                    "id":       pid,
                    "name":     p.get("name", ""),
                    "price":    p.get("price", 0),
                    "category": p.get("category", ""),
                    "brand":    p.get("brand_or_author", ""),
                })
        results.sort(key=lambda x: x["price"])

    elif intent == "product_info":
        buy_counts: dict = defaultdict(int)
        for b in behaviors_cache:
            if b.get("action") in ("purchase", "add_to_cart"):
                buy_counts[int(b["product_id"])] += 1
        top = sorted(buy_counts, key=lambda k: -buy_counts[k])[:8]
        for pid in top:
            p = products_cache.get(pid, {})
            if p:
                results.append({
                    "id":       pid,
                    "name":     p.get("name", ""),
                    "price":    p.get("price", 0),
                    "category": p.get("category", ""),
                    "score":    buy_counts[pid],
                })

    elif intent == "recommend":
        # Simple collaborative: find users with similar purchases
        if user_ref:
            uid = int(user_ref)
            my_prods = {int(b["product_id"]) for b in behaviors_cache
                        if int(b.get("user_id", 0)) == uid}
            peer_buys: dict = defaultdict(int)
            for b in behaviors_cache:
                bid = int(b.get("user_id", 0))
                if bid != uid and int(b["product_id"]) in my_prods:
                    # This user is similar, get their other purchases
                    pass
            for b in behaviors_cache:
                bid = int(b.get("user_id", 0))
                pid = int(b["product_id"])
                if bid != uid and pid not in my_prods and b.get("action") == "purchase":
                    peer_buys[pid] += 1
            top = sorted(peer_buys, key=lambda k: -peer_buys[k])[:8]
            for pid in top:
                p = products_cache.get(pid, {})
                if p:
                    results.append({
                        "id":       pid,
                        "name":     p.get("name", ""),
                        "price":    p.get("price", 0),
                        "category": p.get("category", ""),
                        "score":    peer_buys[pid],
                    })
        else:
            # Cold-start: return popular products
            buy_counts: dict = defaultdict(int)
            for b in behaviors_cache:
                if b.get("action") == "purchase":
                    buy_counts[int(b["product_id"])] += 1
            top = sorted(buy_counts, key=lambda k: -buy_counts[k])[:8]
            for pid in top:
                p = products_cache.get(pid, {})
                if p:
                    results.append({
                        "id":       pid,
                        "name":     p.get("name", ""),
                        "price":    p.get("price", 0),
                        "category": p.get("category", ""),
                        "score":    buy_counts[pid],
                    })

    elif intent == "stats":
        user_count  = len({int(b["user_id"]) for b in behaviors_cache})
        total_events = len(behaviors_cache)
        cat_set     = {p.get("category", "") for p in products_cache.values()}
        results = [{
            "users":      user_count,
            "products":   len(products_cache),
            "categories": len(cat_set),
            "events":     total_events,
        }]

    elif intent == "funnel":
        counts: dict = defaultdict(int)
        for b in behaviors_cache:
            counts[b.get("action", "unknown")] += 1
        funnel_order = ["view", "click", "add_to_cart", "purchase",
                        "wishlist", "compare", "review", "share"]
        for action in funnel_order:
            if action in counts:
                results.append({"action": action, "count": counts[action]})

    elif intent == "category":
        cat_counts: dict = defaultdict(int)
        for p in products_cache.values():
            cat_counts[p.get("category", "unknown")] += 1
        for cat, cnt in sorted(cat_counts.items(), key=lambda x: -x[1]):
            results.append({"category": cat, "product_count": cnt})

    return results[:10]


# â”€â”€ Neo4j retrieval â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def _neo4j_retrieve(driver, intent: str, keyword: str,
                    user_ref: Optional[str]) -> list:
    """Run Cypher query for the given intent and return structured results."""
    try:
        if intent == "vector_search":
            from .vector_store import vector_store
            return vector_store.search(keyword, top_k=5)
            
        if intent == "product_search":
            cypher = _cypher_product_search(keyword)
        elif intent == "recommend":
            cypher = _cypher_recommend(user_ref)
        elif intent == "user_info":
            cypher = _cypher_user_info(user_ref or "0")
        elif intent == "product_info":
            cypher = _cypher_product_info()
        elif intent == "similar":
            cypher = _cypher_similar(keyword)
        elif intent == "category":
            cypher = _cypher_category()
        elif intent == "funnel":
            cypher = _cypher_funnel()
        elif intent == "stats":
            cypher = _cypher_stats()
        else:
            cypher = _cypher_product_search(keyword) if keyword else _cypher_product_info()

        with driver.session() as s:
            return [dict(rec) for rec in s.run(cypher)]
    except Exception as exc:
        logger.warning("Neo4j query failed for intent=%s: %s", intent, exc)
        return []


# â”€â”€ Response Generator â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def generate_response(intent: str, context: list, question: str,
                      user_ref: Optional[str] = None) -> str:
    """Táº¡o cÃ¢u tráº£ lá»i tá»± nhiÃªn báº±ng tiáº¿ng Viá»‡t tá»« dá»¯ liá»‡u tráº£ vá»."""

    if intent == "product_search":
        if not context:
            return "Xin lá»—i, tÃ´i chÆ°a tÃ¬m tháº¥y sáº£n pháº©m phÃ¹ há»£p. Báº¡n thá»­ mÃ´ táº£ chi tiáº¿t hÆ¡n nhÃ©!"
        lines = [f"  â€¢ {r.get('name', 'N/A')} â€” {float(r.get('price', 0)):,.0f} VND"
                 f" | {r.get('category', '')}" for r in context[:5]]
        return (
            f"ðŸ” Káº¿t quáº£ tÃ¬m kiáº¿m â€” TÃ¬m tháº¥y {len(context)} sáº£n pháº©m:\n" +
            "\n".join(lines) +
            "\nBáº¡n muá»‘n tÃ´i tÆ° váº¥n thÃªm vá» sáº£n pháº©m nÃ o khÃ´ng?"
        )

    elif intent == "recommend":
        if not context:
            return "TÃ´i chÆ°a cÃ³ Ä‘á»§ dá»¯ liá»‡u Ä‘á»ƒ gá»£i Ã½. HÃ£y thÃªm hÃ nh vi mua sáº¯m Ä‘á»ƒ tÃ´i cÃ¡ nhÃ¢n hoÃ¡ gá»£i Ã½ nhÃ©!"
        suffix = f" cho {user_ref}" if user_ref else " phá»• biáº¿n"
        lines = [f"  â€¢ {r.get('name', 'N/A')} â€” {float(r.get('price', 0)):,.0f} VND"
                 f" | {r.get('category', '')}" for r in context[:6]]
        return (
            f"ðŸŽ¯ Gá»£i Ã½ sáº£n pháº©m{suffix}:\n" +
            "\n".join(lines) +
            "\nBáº¡n cÃ³ muá»‘n xem thÃªm sáº£n pháº©m tÆ°Æ¡ng tá»± khÃ´ng?"
        )

    elif intent == "user_info":
        if not context:
            return f"KhÃ´ng tÃ¬m tháº¥y thÃ´ng tin hÃ nh vi cho user {user_ref}."
        uid_str  = context[0].get("username") or f"user_{user_ref}"
        utype    = context[0].get("user_type", "regular")
        lines    = [f"  â€¢ {r.get('action', '?').upper()}: {r.get('cnt', 0)} láº§n"
                    f" (e.g. {', '.join(r.get('products', [])[:2])})"
                    for r in context[:5]]
        return (
            f"ðŸ‘¤ ThÃ´ng tin hÃ nh vi {uid_str} (Loáº¡i: {utype}):\n" +
            "\n".join(lines)
        )

    elif intent == "product_info":
        if not context:
            return "Hiá»‡n chÆ°a cÃ³ dá»¯ liá»‡u vá» sáº£n pháº©m phá»• biáº¿n."
        lines = [f"  {i+1}. {r.get('name', 'N/A')} â€” {float(r.get('price', 0)):,.0f} VND"
                 f" ({r.get('unique_users', r.get('score', '?'))} users)"
                 for i, r in enumerate(context[:8])]
        return "ðŸ”¥ Top sáº£n pháº©m bÃ¡n cháº¡y:\n" + "\n".join(lines)

    elif intent == "similar":
        if not context:
            return "KhÃ´ng tÃ¬m tháº¥y sáº£n pháº©m tÆ°Æ¡ng tá»±."
        lines = [f"  â€¢ {r.get('name', 'N/A')} â€” {float(r.get('price', 0)):,.0f} VND"
                 f" | {r.get('category', '')}" for r in context[:6]]
        return "ðŸ”— Sáº£n pháº©m tÆ°Æ¡ng tá»±:\n" + "\n".join(lines)

    elif intent == "vector_search":
        if not context:
            return "KhÃ´ng tÃ¬m tháº¥y sáº£n pháº©m nÃ o khá»›p vá»›i mÃ´ táº£ cá»§a báº¡n."
        lines = [f"  â€¢ {r.get('metadata', {}).get('name', 'N/A')} â€” {float(r.get('metadata', {}).get('price', 0)):,.0f} VND"
                 for r in context[:5]]
        return "ðŸ§  TÃ¬m tháº¥y cÃ¡c sáº£n pháº©m phÃ¹ há»£p vá»›i mÃ´ táº£ cá»§a báº¡n:\n" + "\n".join(lines)

    elif intent == "category":
        if not context:
            return "KhÃ´ng tÃ¬m tháº¥y thÃ´ng tin danh má»¥c."
        lines = [f"  â€¢ {r.get('category', 'N/A')}: {r.get('product_count', 0)} sáº£n pháº©m"
                 for r in context[:8]]
        return "ðŸ“‚ Danh má»¥c sáº£n pháº©m:\n" + "\n".join(lines)

    elif intent == "funnel":
        if not context:
            return "ChÆ°a cÃ³ dá»¯ liá»‡u funnel."
        funnel_vi = {
            "view": "Xem", "click": "Click", "add_to_cart": "ThÃªm giá»",
            "purchase": "Mua", "wishlist": "YÃªu thÃ­ch", "compare": "So sÃ¡nh",
            "review": "ÄÃ¡nh giÃ¡", "share": "Chia sáº»",
        }
        lines = []
        for r in context:
            action_key = str(r.get("action", "?")).lower()
            label = funnel_vi.get(action_key, action_key)
            count = int(r.get("cnt", r.get("count", 0)))
            lines.append(f"  {label:<12}: {count:>8,}")
        return "ðŸ“Š PhÃ¢n tÃ­ch Funnel hÃ nh vi:\n" + "\n".join(lines)

    elif intent == "stats":
        if not context:
            return "KhÃ´ng táº£i Ä‘Æ°á»£c thá»‘ng kÃª há»‡ thá»‘ng."
        r = context[0]
        return (
            f"ðŸ“ˆ Tá»•ng quan há»‡ thá»‘ng Knowledge Graph:\n"
            f"  â€¢ Users     : {r.get('users', '?'):,}\n"
            f"  â€¢ Products  : {r.get('products', '?'):,}\n"
            f"  â€¢ Categories: {r.get('categories', '?'):,}\n"
            f"  â€¢ Edges     : {r.get('edges', r.get('events', '?')):,}"
        )

    # general fallback
    if context:
        lines = [f"  â€¢ {r.get('name', str(r))}" for r in context[:5]]
        return "ÄÃ¢y lÃ  káº¿t quáº£ tÃ´i tÃ¬m Ä‘Æ°á»£c:\n" + "\n".join(lines)
    return (
        "Xin lá»—i, tÃ´i chÆ°a hiá»ƒu yÃªu cáº§u cá»§a báº¡n. "
        "Báº¡n cÃ³ thá»ƒ há»i vá»: tÃ¬m sáº£n pháº©m, gá»£i Ã½ mua hÃ ng, "
        "thá»‘ng kÃª, danh má»¥c, hoáº·c sáº£n pháº©m tÆ°Æ¡ng tá»± nhÃ©!"
    )


# â”€â”€ Main RAG Chat Function â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€

def rag_chat(
    question: str,
    driver=None,
    products_cache: Optional[dict] = None,
    behaviors_cache: Optional[list] = None,
) -> dict:
    """
    Main RAG chatbot entry point.

    Args:
        question       : User's natural-language question (Vietnamese/English).
        driver         : Neo4j driver instance (optional â€” falls back to in-memory).
        products_cache : {product_id: product_dict} for in-memory fallback.
        behaviors_cache: list of behavior dicts for in-memory fallback.

    Returns:
        {answer, intent, keyword, context_count}
    """
    intent   = detect_intent(question)
    keyword  = extract_keyword(question)
    user_ref = extract_user_ref(question)

    logger.info("RAG chat | intent=%s | keyword=%s | user=%s", intent, keyword, user_ref)

    # Retrieve
    if driver is not None:
        context = _neo4j_retrieve(driver, intent, keyword, user_ref)
    elif products_cache:
        context = _inmem_retrieve(
            intent, keyword, user_ref,
            products_cache or {},
            behaviors_cache or [],
        )
    else:
        context = []

    # Generate
    answer = generate_response(intent, context, question, user_ref)

    return {
        "answer":        answer,
        "intent":        intent,
        "keyword":       keyword,
        "user_ref":      user_ref,
        "context_count": len(context),
    }
