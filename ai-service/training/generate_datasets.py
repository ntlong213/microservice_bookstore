"""
Generates the active AI Service dataset for training and recommendation.

Active dataset: 2,000 users x 500 products x ~20,000 events
                (avg 10/user, power-law)

Output files in app/data/:
  products_catalog.csv
  users_catalog.csv
  user_behaviors.csv

Run:
  python -m training.generate_datasets
  (from ai-service/ root)
"""
import csv
import math
import random
from datetime import datetime, timedelta
from pathlib import Path

random.seed(42)

DATA_DIR = Path(__file__).parent.parent / "app" / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

# ═══════════════════════════════════════════════════════════
#  PRODUCT CATALOG BUILDER
# ═══════════════════════════════════════════════════════════

# 41 real products (mirrors seed_products.py)
REAL_PRODUCTS = [
    (1,  "Clean Code",                             "book",        "Sách Lập Trình",      18.99, "programming,clean code,agile",          "Robert C. Martin"),
    (2,  "The Pragmatic Programmer",                "book",        "Sách Lập Trình",      22.50, "programming,career,software",           "David Thomas"),
    (3,  "Design Patterns",                         "book",        "Sách Lập Trình",      25.00, "design patterns,OOP,architecture",      "Gang of Four"),
    (4,  "Lập Trình Python Từ Cơ Bản Đến Nâng Cao","book",        "Sách Lập Trình",       9.99, "python,programming,tiếng việt",         "Nguyễn Văn An"),
    (5,  "Tư Duy Nhanh và Chậm",                   "book",        "Sách Kinh Doanh",     12.50, "psychology,decision making,thinking",   "Daniel Kahneman"),
    (6,  "Khởi Nghiệp Tinh Gọn",                   "book",        "Sách Kinh Doanh",     10.99, "startup,entrepreneurship,lean",         "Eric Ries"),
    (7,  "Atomic Habits",                           "book",        "Sách Kinh Doanh",     14.99, "habits,self improvement,productivity",  "James Clear"),
    (8,  "Nhà Giả Kim",                             "book",        "Sách Văn Học",         7.50, "novel,philosophy,inspirational",        "Paulo Coelho"),
    (9,  "Sapiens: Lược Sử Loài Người",             "book",        "Sách Văn Học",        16.99, "history,science,humanity",              "Yuval Noah Harari"),
    (10, "Đắc Nhân Tâm",                            "book",        "Sách Văn Học",         8.99, "psychology,communication,self help",    "Dale Carnegie"),
    (11, "JavaScript: The Good Parts",              "book",        "Sách Lập Trình",      16.99, "javascript,web,programming,frontend",   "Douglas Crockford"),
    (12, "You Don't Know JS: Scope and Closures",   "book",        "Sách Lập Trình",      14.50, "javascript,scope,closure,advanced",     "Kyle Simpson"),
    (13, "Dune - Xứ Cát",                           "book",        "Sách Văn Học",        13.99, "sci-fi,novel,epic,fantasy",             "Frank Herbert"),
    (14, "Số Đỏ",                                   "book",        "Sách Văn Học",         6.99, "văn học việt,trào phúng,cổ điển",       "Vũ Trọng Phụng"),
    (15, "Thinking in Systems",                     "book",        "Sách Kinh Doanh",     19.99, "systems thinking,management",          "Donella Meadows"),
    (16, "Deep Work",                               "book",        "Sách Kinh Doanh",     15.99, "productivity,focus,career,deep work",   "Cal Newport"),
    (17, "The Lean Startup",                        "book",        "Sách Kinh Doanh",     11.99, "startup,lean,entrepreneurship",         "Eric Ries"),
    (18, "MacBook Air M2 13 inch",                  "electronics", "Laptop & PC",       1149.00, "laptop,apple,M2,ultrabook",             "Apple"),
    (19, "Dell XPS 15 9530",                        "electronics", "Laptop & PC",       1599.00, "laptop,dell,gaming,creator",            "Dell"),
    (20, "ASUS ZenBook 14 OLED",                    "electronics", "Laptop & PC",        849.00, "laptop,asus,OLED,ultrabook",            "ASUS"),
    (21, "iPhone 15 Pro Max 256GB",                 "electronics", "Điện thoại",        1199.00, "iphone,apple,smartphone,5G",            "Apple"),
    (22, "Samsung Galaxy S24 Ultra",                "electronics", "Điện thoại",        1099.00, "samsung,android,smartphone,S Pen",      "Samsung"),
    (23, "Sony WH-1000XM5",                         "electronics", "Thiết bị âm thanh",  329.00, "headphone,sony,ANC,bluetooth",          "Sony"),
    (24, "JBL Charge 5",                            "electronics", "Thiết bị âm thanh",  149.99, "speaker,JBL,bluetooth,waterproof",      "JBL"),
    (25, "iPad Pro M4 11 inch",                     "electronics", "Điện thoại",         999.00, "ipad,apple,M4,tablet",                  "Apple"),
    (26, "Apple AirPods Pro 2nd Gen",               "electronics", "Thiết bị âm thanh",  249.00, "airpods,apple,TWS,ANC,bluetooth",       "Apple"),
    (27, "Xiaomi Redmi Note 13 Pro 256GB",          "electronics", "Điện thoại",         329.00, "xiaomi,android,smartphone,midrange",    "Xiaomi"),
    (28, "Logitech MX Master 3S",                   "electronics", "Phụ kiện",            99.99, "mouse,logitech,wireless,ergonomic",     "Logitech"),
    (29, "Samsung 27-inch 4K Monitor",              "electronics", "Phụ kiện",           399.00, "monitor,samsung,4K,UHD,display",        "Samsung"),
    (30, "Bàn phím cơ Keychron K2 Pro",             "electronics", "Phụ kiện",            89.99, "keyboard,mechanical,keychron,RGB",      "Keychron"),
    (31, "Áo Sơ Mi Nam Oxford Premium",             "fashion",     "Áo nam",              29.99, "sơ mi,nam,oxford,formal,cotton",        "Local Brand"),
    (32, "Áo Thun Nam Polo Ralph Lauren",           "fashion",     "Áo nam",              49.99, "polo,nam,ralph lauren,casual",          "Ralph Lauren"),
    (33, "Áo Khoác Bomber Nam Uniqlo",              "fashion",     "Áo nam",              59.99, "áo khoác,bomber,nam,Uniqlo,streetwear", "Uniqlo"),
    (34, "Quần Jean Nam Levi's 511 Slim Fit",       "fashion",     "Quần & Váy",          69.99, "quần jean,levi's,nam,slim fit",         "Levi's"),
    (35, "Váy Maxi Hoa Nữ Zara",                   "fashion",     "Quần & Váy",          39.99, "váy,nữ,maxi,zara,boho",                 "Zara"),
    (36, "Quần Tây Nam Ống Suông Business",         "fashion",     "Quần & Váy",          45.00, "quần tây,nam,formal,office",            "Local Brand"),
    (37, "Áo Hoodie Nam Oversize Unisex",           "fashion",     "Áo nam",              39.99, "hoodie,oversize,unisex,streetwear",     "Local Brand"),
    (38, "Giày Nike Air Force 1 Low White",         "fashion",     "Giày dép",           110.00, "nike,sneaker,air force 1,classic",      "Nike"),
    (39, "Giày Adidas Stan Smith",                  "fashion",     "Giày dép",            95.00, "adidas,sneaker,stan smith,leather",     "Adidas"),
    (40, "Túi Tote Canvas Minimalist",              "fashion",     "Túi xách",            24.99, "túi tote,canvas,unisex,minimalist",     "Local Brand"),
    (41, "Ba Lô Laptop Samsonite Cityscape",        "fashion",     "Túi xách",            79.99, "ba lô,samsonite,laptop bag,travel",     "Samsonite"),
]

# ── Synthetic product templates ──────────────────────────────────────────────

PROG_LANGS   = ["Python", "JavaScript", "Java", "C++", "Rust", "Go", "TypeScript",
                "Swift", "Kotlin", "PHP", "Ruby", "Scala", "R", "Dart", "Elixir"]
PROG_TOPICS  = ["Advanced", "Deep Dive", "Complete Guide", "In Practice",
                "Essentials", "Mastery", "From Zero", "Pro Tips", "Cookbook"]
BIZ_AUTHORS  = ["Peter Drucker", "Clayton Christensen", "Jim Collins",
                "Malcolm Gladwell", "Simon Sinek", "Seth Godin", "Ray Dalio",
                "Tony Robbins", "Tim Ferriss", "Reid Hoffman"]
BIZ_TOPICS   = ["Leadership Excellence", "Growth Mindset", "Digital Marketing",
                "Financial Freedom", "Startup Secrets", "Negotiation Skills",
                "Brand Building", "Customer Success", "Innovation Framework",
                "Agile Management", "Remote Work", "Data-Driven Decisions"]
LIT_AUTHORS  = ["Haruki Murakami", "Gabriel García Márquez", "Toni Morrison",
                "George Orwell", "J.K. Rowling", "Isaac Asimov", "Nguyễn Nhật Ánh",
                "Truyện Kiều Author", "Nam Quốc Sơn Hà", "Dạy Con Làm Giàu"]
LIT_TOPICS   = ["Hành Trình Tìm Kiếm", "Bóng Tối Và Ánh Sáng", "Cuộc Đời Thực",
                "Những Giấc Mơ", "Tình Yêu Vĩnh Cửu", "Chiến Tranh Và Hòa Bình",
                "Biển Đêm", "Ngàn Mặt Trời Rực Rỡ", "Cánh Đồng Bất Tận"]

LAPTOP_BRANDS  = ["Apple", "Dell", "ASUS", "Lenovo", "HP", "Acer", "MSI",
                  "Razer", "Microsoft", "Huawei", "LG", "Samsung"]
LAPTOP_SERIES  = ["Pro", "Air", "Ultra", "Gaming", "Creator", "Business",
                  "Slim", "Studio", "Flex", "ThinkPad"]
PHONE_BRANDS   = ["Apple", "Samsung", "Google", "OnePlus", "Xiaomi", "OPPO",
                  "Vivo", "Sony", "Nokia", "Motorola", "Realme", "Nothing"]
AUDIO_BRANDS   = ["Sony", "Bose", "Sennheiser", "Audio-Technica", "JBL",
                  "Jabra", "Plantronics", "Beyerdynamic", "AKG", "Anker"]
AUDIO_TYPES    = ["Headphone", "Earbuds TWS", "Speaker Bluetooth", "Soundbar",
                  "Microphone", "DAC Amp"]
ACC_BRANDS     = ["Logitech", "Razer", "SteelSeries", "Corsair", "HyperX",
                  "Belkin", "Anker", "Ugreen", "Baseus", "Nillkin"]
ACC_TYPES      = ["Bàn phím cơ", "Chuột không dây", "Màn hình", "Webcam",
                  "Dock USB-C", "Đế tản nhiệt", "Túi đựng laptop", "Hub HDMI"]

FASHION_TOPS_M  = ["Áo Polo Nam Slim Fit", "Áo Thun Nam Basic", "Áo Khoác Denim Nam",
                   "Áo Cardigan Nam Len", "Áo Flannel Nam Caro", "Áo Blazer Nam Casual"]
FASHION_TOPS_F  = ["Áo Blouse Nữ Công Sở", "Áo Croptop Nữ", "Áo Len Nữ Oversized",
                   "Áo Sơ Mi Nữ Linen", "Áo Hoodie Nữ", "Áo Khoác Nữ Dáng Dài"]
FASHION_BOTTOMS = ["Quần Short Nam Kaki", "Chân Váy Nữ Midi", "Quần Legging Nữ",
                   "Quần Cargo Nam", "Quần Culottes Nữ", "Quần Jogger Unisex"]
FASHION_SHOES   = ["Giày Vans Old Skool", "Giày New Balance 574", "Sandal Birkenstock",
                   "Boot Dr. Martens 1460", "Giày Puma Suede Classic", "Slip-on Vans"]
FASHION_BAGS    = ["Balo Du Lịch Deuter", "Túi Messenger Leather", "Ví Da Nam Fossil",
                   "Clutch Nữ Evening", "Túi Crossbody Mini", "Balo Thể Thao Nike"]
FASHION_BRANDS  = ["Zara", "H&M", "Uniqlo", "Mango", "Levi's", "Nike", "Adidas",
                   "Local Brand", "Gucci Inspired", "Calvin Klein"]


def _make_products(count: int) -> list:
    """
    Build a catalog of exactly `count` products.
    First 41 are the real products; the rest are generated synthetically.
    """
    pid   = len(REAL_PRODUCTS) + 1
    items = list(REAL_PRODUCTS)

    def add(name, ptype, cat, price, tags, brand):
        nonlocal pid
        items.append((pid, name, ptype, cat, round(price, 2), tags, brand))
        pid += 1

    # Synthetic books
    while len(items) < count and len([x for x in items if x[2] == "book"]) < count * 0.35:
        lang  = random.choice(PROG_LANGS)
        topic = random.choice(PROG_TOPICS)
        name  = f"{lang} {topic}"
        price = round(random.uniform(8.99, 29.99), 2)
        add(name, "book", "Sách Lập Trình", price,
            f"{lang.lower()},programming,{topic.lower()}", f"Author {lang}")

    while len(items) < count and len([x for x in items if x[2] == "book"]) < count * 0.35:
        topic = random.choice(BIZ_TOPICS)
        author = random.choice(BIZ_AUTHORS)
        price  = round(random.uniform(9.99, 24.99), 2)
        add(topic, "book", "Sách Kinh Doanh", price,
            f"business,{topic.lower().replace(' ', ',')}", author)

    while len(items) < count and len([x for x in items if x[2] == "book"]) < count * 0.35:
        topic  = random.choice(LIT_TOPICS)
        author = random.choice(LIT_AUTHORS)
        price  = round(random.uniform(6.99, 19.99), 2)
        add(topic, "book", "Sách Văn Học", price,
            f"novel,literature,{topic.lower().replace(' ', ',')}", author)

    # Synthetic electronics
    while len(items) < count and len([x for x in items if x[2] == "electronics"]) < count * 0.40:
        brand  = random.choice(LAPTOP_BRANDS)
        series = random.choice(LAPTOP_SERIES)
        model  = random.randint(10, 99)
        name   = f"{brand} {series} {model}"
        price  = round(random.uniform(499, 2499), 2)
        add(name, "electronics", "Laptop & PC", price,
            f"laptop,{brand.lower()},{series.lower()},ultrabook", brand)

    while len(items) < count and len([x for x in items if x[2] == "electronics"]) < count * 0.40:
        brand = random.choice(PHONE_BRANDS)
        model = random.randint(10, 30)
        spec  = random.choice(["128GB", "256GB", "512GB"])
        name  = f"{brand} {model} {spec}"
        price = round(random.uniform(199, 1299), 2)
        add(name, "electronics", "Điện thoại", price,
            f"smartphone,{brand.lower()},android,5G", brand)

    while len(items) < count and len([x for x in items if x[2] == "electronics"]) < count * 0.40:
        brand = random.choice(AUDIO_BRANDS)
        atype = random.choice(AUDIO_TYPES)
        model = random.randint(100, 999)
        name  = f"{brand} {atype} {model}"
        price = round(random.uniform(29.99, 499), 2)
        add(name, "electronics", "Thiết bị âm thanh", price,
            f"audio,{brand.lower()},{atype.lower()},bluetooth", brand)

    while len(items) < count and len([x for x in items if x[2] == "electronics"]) < count * 0.40:
        brand = random.choice(ACC_BRANDS)
        atype = random.choice(ACC_TYPES)
        model = random.randint(1, 9)
        name  = f"{brand} {atype} V{model}"
        price = round(random.uniform(19.99, 299), 2)
        add(name, "electronics", "Phụ kiện", price,
            f"accessory,{brand.lower()},{atype.lower()}", brand)

    # Synthetic fashion
    while len(items) < count:
        kind  = random.choice(["tops_m", "tops_f", "bottoms", "shoes", "bags"])
        brand = random.choice(FASHION_BRANDS)
        if kind == "tops_m":
            base = random.choice(FASHION_TOPS_M)
            cat  = "Áo nam"
        elif kind == "tops_f":
            base = random.choice(FASHION_TOPS_F)
            cat  = "Áo nữ"
        elif kind == "bottoms":
            base = random.choice(FASHION_BOTTOMS)
            cat  = "Quần & Váy"
        elif kind == "shoes":
            base = random.choice(FASHION_SHOES)
            cat  = "Giày dép"
        else:
            base = random.choice(FASHION_BAGS)
            cat  = "Túi xách"
        model = random.randint(1, 99)
        name  = f"{base} {brand} S{model}"
        price = round(random.uniform(14.99, 149.99), 2)
        add(name, "fashion", cat, price,
            f"fashion,{cat.lower()},{brand.lower()}", brand)

    return items[:count]


# ═══════════════════════════════════════════════════════════
#  USER PROFILE BUILDER
# ═══════════════════════════════════════════════════════════

AGE_GROUPS = ["18-24", "25-34", "35-44", "45-54", "55+"]
GENDERS    = ["male", "female", "other"]
LOCATIONS  = ["Hà Nội", "TP.HCM", "Đà Nẵng", "Cần Thơ", "Hải Phòng",
              "Huế", "Nha Trang", "Vũng Tàu", "Bình Dương", "Đồng Nai"]
ACTIONS    = ["view", "click", "add_to_cart", "purchase",
              "wishlist", "compare", "review", "share"]

# Dataset A personas (5 types, compact)
PERSONAS_A = {
    "tech_reader":     {"book": 0.40, "electronics": 0.40, "fashion": 0.20},
    "fashionista":     {"book": 0.10, "electronics": 0.20, "fashion": 0.70},
    "bookworm":        {"book": 0.70, "electronics": 0.20, "fashion": 0.10},
    "tech_enthusiast": {"book": 0.10, "electronics": 0.70, "fashion": 0.20},
    "general":         {"book": 0.33, "electronics": 0.33, "fashion": 0.34},
}

# Dataset B/C segments (5 types, realistic)
PERSONAS_B = {
    "tech_enthusiast": {"book": 0.15, "electronics": 0.65, "fashion": 0.20},
    "book_reader":     {"book": 0.70, "electronics": 0.15, "fashion": 0.15},
    "fashion_lover":   {"book": 0.15, "electronics": 0.15, "fashion": 0.70},
    "mixed_shopper":   {"book": 0.33, "electronics": 0.33, "fashion": 0.34},
    "bargain_hunter":  {"book": 0.30, "electronics": 0.35, "fashion": 0.35},
}


def _make_users(count: int, personas: dict, prefix: str = "user") -> list:
    rows = []
    persona_list = list(personas.keys())
    base_date    = datetime(2023, 1, 1)
    for uid in range(1, count + 1):
        persona      = persona_list[(uid - 1) % len(persona_list)]
        persona      = random.choice(persona_list)
        age_group    = random.choice(AGE_GROUPS)
        gender       = random.choice(GENDERS)
        location     = random.choice(LOCATIONS)
        reg_date     = (base_date + timedelta(days=random.randint(0, 730))).strftime("%Y-%m-%d")
        total_orders = random.randint(0, 50)
        segment      = persona
        rows.append([
            uid, f"{prefix}_{uid:05d}", f"{prefix}{uid}@example.com",
            age_group, gender, location, segment, persona, reg_date, total_orders,
        ])
    return rows


# ═══════════════════════════════════════════════════════════
#  BEHAVIOR GENERATOR
# ═══════════════════════════════════════════════════════════

# Popularity weights — power law (top 20% products get ~80% traffic)
def _popularity_weights(product_ids: list) -> list:
    n = len(product_ids)
    weights = [1 / math.log(i + 2) for i in range(n)]
    perm = list(range(n))
    random.shuffle(perm)
    shuffled = [0.0] * n
    for i, p in enumerate(perm):
        shuffled[p] = weights[i]
    return shuffled


def _make_behaviors(
    users: list,
    products: list,
    target_events: int,
    personas: dict,
    sparse: bool = False,
) -> list:
    """
    Generate realistic funnel behaviors.

    sparse=True: each user touches only ~1.6% of products (Dataset C style).
    sparse=False: denser interaction (Dataset A/B style).
    """
    # Group products by type
    prod_by_type: dict[str, list] = {"book": [], "electronics": [], "fashion": []}
    for p in products:
        pt = p[2] if isinstance(p, tuple) else p["product_type"]
        pid = p[0] if isinstance(p, tuple) else p["product_id"]
        if pt in prod_by_type:
            prod_by_type[pt].append(pid)

    # Popularity weights per type
    weights_by_type = {
        pt: _popularity_weights(pids) for pt, pids in prod_by_type.items()
    }

    # User persona lookup
    user_persona = {
        int(u[0]): u[7] for u in users
    }

    base_ts   = int(datetime(2023, 1, 1).timestamp())
    end_ts    = int(datetime(2024, 12, 31).timestamp())
    rows      = []
    session_id = 1000

    # Compute sessions per user to reach target
    num_users = len(users)
    avg_events_per_session = 3.5
    total_sessions_needed  = target_events / avg_events_per_session
    sessions_per_user      = max(2, int(total_sessions_needed / num_users))

    catalog_size  = len(products)
    max_prod_touch = max(10, int(catalog_size * (0.016 if sparse else 0.10)))

    for u in users:
        uid     = int(u[0])
        persona = user_persona.get(uid, "general")
        if persona not in personas:
            persona = list(personas.keys())[0]
        prefs   = personas[persona]

        num_sessions  = random.randint(
            max(2, sessions_per_user - 2),
            sessions_per_user + 4,
        )
        user_ts       = base_ts + random.randint(0, 3600 * 24 * 60)
        touched_prods: set = set()

        for _ in range(num_sessions):
            if len(rows) >= target_events * 1.05:
                break
            if user_ts >= end_ts:
                break

            session_id += 1
            session_ts = user_ts + random.randint(0, 3600 * 24 * 7)

            # Choose product type
            types  = list(prefs.keys())
            wts    = list(prefs.values())
            ptype  = random.choices(types, weights=wts, k=1)[0]

            if not prod_by_type[ptype]:
                continue

            # Bargain hunters prefer cheaper products
            if persona == "bargain_hunter":
                pid_pool = prod_by_type[ptype]
                # Choose from bottom-50% price products in this type
                focus_pid = random.choice(pid_pool[:max(1, len(pid_pool) // 2)])
                w_pool = [1.0] * len(pid_pool) # dummy weight for consistency
            else:
                pid_pool  = prod_by_type[ptype]
                w_pool    = weights_by_type[ptype]
                focus_pid = random.choices(pid_pool, weights=w_pool, k=1)[0]

            # Sparse mode: skip if already touched too many products
            if sparse and len(touched_prods) >= max_prod_touch:
                focus_pid = random.choice(list(touched_prods)) if touched_prods else focus_pid

            touched_prods.add(focus_pid)

            # Funnel simulation
            funnel = ["view"]
            if random.random() < 0.70:  funnel.append("click")
            if random.random() < 0.40:  funnel.append("add_to_cart")
            if random.random() < 0.22:  funnel.append("purchase")
            if random.random() < 0.18:  funnel.append("wishlist")
            if ptype == "electronics" and random.random() < 0.25:
                funnel.append("compare")
            if "purchase" in funnel and random.random() < 0.35:
                funnel.append("review")
            if random.random() < 0.06:  funnel.append("share")

            for action in funnel:
                if random.random() < 0.65 or not prod_by_type[ptype]:
                    pid = focus_pid
                else:
                    pid = random.choices(pid_pool, weights=w_pool, k=1)[0]
                event_ts   = session_ts + random.randint(0, 1800)
                session_ts = event_ts   + random.randint(10, 300)
                rows.append({
                    "user_id":    uid,
                    "product_id": pid,
                    "action":     action,
                    "timestamp":  event_ts,
                    "session_id": session_id,
                })

            user_ts = session_ts + random.randint(3600, 3600 * 48)

    # Trim/extend to target
    random.shuffle(rows)
    rows = rows[:target_events]
    rows.sort(key=lambda r: (r["user_id"], r["timestamp"]))
    return rows


# ═══════════════════════════════════════════════════════════
#  WRITERS
# ═══════════════════════════════════════════════════════════

def _write_products(products: list, path: Path) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["product_id", "name", "product_type", "category",
                    "price", "tags", "brand_or_author"])
        w.writerows(products)


def _write_users(users: list, path: Path) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["user_id", "username", "email", "age_group", "gender",
                    "location", "segment", "persona", "registration_date", "total_orders"])
        w.writerows(users)


def _write_behaviors(behaviors: list, path: Path) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["user_id", "product_id", "action",
                                          "timestamp", "session_id"])
        w.writeheader()
        w.writerows(behaviors)


def _action_stats(behaviors: list) -> dict:
    counts: dict = {}
    for r in behaviors:
        counts[r["action"]] = counts.get(r["action"], 0) + 1
    return counts


# ═══════════════════════════════════════════════════════════
#  DATASET GENERATORS
# ═══════════════════════════════════════════════════════════

def generate_active_dataset() -> None:
    """Generate the single active dataset used by training and runtime APIs."""
    print("\n-- Active Dataset (Medium/Realistic) -------------------------")
    random.seed(123)
    products  = _make_products(500)
    users     = _make_users(2000, PERSONAS_B, prefix="user_b")
    behaviors = _make_behaviors(users, products, target_events=20000,
                                personas=PERSONAS_B, sparse=False)

    _write_products(products,  DATA_DIR / "products_catalog.csv")
    _write_users(users,        DATA_DIR / "users_catalog.csv")
    _write_behaviors(behaviors, DATA_DIR / "user_behaviors.csv")

    stats = _action_stats(behaviors)
    print(f"  Products  : {len(products)}")
    print(f"  Users     : {len(users)}")
    print(f"  Events    : {len(behaviors):,}")
    print(f"  Avg/user  : {len(behaviors)/len(users):.1f}")
    print(f"  Actions   :")
    for a in ACTIONS:
        print(f"    {a:<15}: {stats.get(a, 0):>5,}")
    print(f"  [Active files updated]")

# ═══════════════════════════════════════════════════════════
#  ENTRY POINT
# ═══════════════════════════════════════════════════════════

def main():
    print("=" * 60)
    print("  Generating Active Dataset for AI Service")
    print("=" * 60)
    print(f"  Output dir: {DATA_DIR}\n")

    generate_active_dataset()

    print("\n" + "=" * 60)
    print("  Summary")
    print("=" * 60)
    print(f"  {'Dataset':<10} {'Users':>8} {'Products':>10} {'Events':>10}")
    print(f"  {'-'*40}")
    print(f"  {'Active':<10} {'2,000':>8} {'500':>10} {'~20,000':>10}")
    print()
    print("  Active files: products_catalog.csv, users_catalog.csv, user_behaviors.csv")
    print("  Run: python -m training.train_evaluate  (to train models)")
    print("=" * 60)


if __name__ == "__main__":
    main()

