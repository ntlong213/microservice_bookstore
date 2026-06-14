import datetime
from django.core.management.base import BaseCommand
from app.models import (
    CategoryModel, BrandModel, AuthorModel, PublisherModel,
    BookModel, ElectronicModel, FashionModel, DomainStatus,
)


CATEGORIES = [
    ("Sách Lập Trình",   "sach-lap-trinh",   "Sách về công nghệ, lập trình, CNTT"),
    ("Sách Kinh Doanh",  "sach-kinh-doanh",  "Kinh tế, quản trị, marketing"),
    ("Sách Văn Học",     "sach-van-hoc",      "Tiểu thuyết, truyện ngắn, thơ ca"),
    ("Laptop & PC",      "laptop-pc",         "Máy tính xách tay và máy tính để bàn"),
    ("Điện thoại",       "dien-thoai",        "Smartphone và phụ kiện"),
    ("Thiết bị âm thanh","thiet-bi-am-thanh", "Tai nghe, loa, thiết bị âm thanh"),
    ("Áo nam",           "ao-nam",            "Áo sơ mi, áo thun, áo khoác nam"),
    ("Quần & Váy",       "quan-vay",          "Quần jeans, quần tây, váy đầm"),
    ("Phụ kiện",         "phu-kien",          "Chuột, bàn phím, màn hình, phụ kiện máy tính"),
    ("Giày dép",         "giay-dep",          "Giày thể thao, giày da, dép"),
    ("Túi xách",         "tui-xach",          "Túi xách nữ, ba lô, ví da"),
]

BOOKS = [
    # (name, price, orig_price, stock, author, publisher, isbn, pages, lang, year, desc, image, cat_slug, tags)
    (
        "Clean Code: A Handbook of Agile Software Craftsmanship",
        18.99, 24.99, 50,
        "Robert C. Martin", "Prentice Hall", "978-0132350884", 431,
        "English", 2008,
        "Hướng dẫn viết code sạch, dễ đọc và dễ bảo trì. Kinh điển cho mọi lập trình viên.",
        "https://m.media-amazon.com/images/I/41xShlnTZTL._SX376_BO1,204,203,200_.jpg",
        "sach-lap-trinh", "programming,clean code,agile"
    ),
    (
        "The Pragmatic Programmer",
        22.50, 29.99, 35,
        "David Thomas & Andrew Hunt", "Addison-Wesley", "978-0135957059", 352,
        "English", 2019,
        "Cẩm nang nghề lập trình viên thực chiến - từ tư duy đến kỹ năng chuyên nghiệp.",
        "https://m.media-amazon.com/images/I/51A7nWkWLaL._SX380_BO1,204,203,200_.jpg",
        "sach-lap-trinh", "programming,career,software"
    ),
    (
        "Design Patterns: Elements of Reusable Object-Oriented Software",
        25.00, 34.99, 28,
        "Gang of Four", "Addison-Wesley", "978-0201633610", 395,
        "English", 1994,
        "Cuốn sách kinh điển về các mẫu thiết kế phần mềm hướng đối tượng.",
        "https://m.media-amazon.com/images/I/51szD9HC9pL._SX395_BO1,204,203,200_.jpg",
        "sach-lap-trinh", "design patterns,OOP,software architecture"
    ),
    (
        "Lập Trình Python Từ Cơ Bản Đến Nâng Cao",
        9.99, 14.99, 80,
        "Nguyễn Văn An", "NXB Thông Tin và Truyền Thông", "978-6048895123", 380,
        "Tiếng Việt", 2023,
        "Học Python từ con số 0, bao gồm cú pháp cơ bản, OOP, xử lý file, web scraping và data science.",
        "https://via.placeholder.com/300x400/4F46E5/white?text=Python+Book",
        "sach-lap-trinh", "python,programming,tiếng việt"
    ),
    (
        "Tư Duy Nhanh và Chậm",
        12.50, 17.00, 60,
        "Daniel Kahneman", "NXB Thế Giới", "978-6049747823", 512,
        "Tiếng Việt", 2022,
        "Khám phá hai hệ thống tư duy của con người và cách chúng ảnh hưởng đến quyết định.",
        "https://via.placeholder.com/300x400/0F766E/white?text=Tu+Duy+Nhanh",
        "sach-kinh-doanh", "psychology,decision making,thinking"
    ),
    (
        "Khởi Nghiệp Tinh Gọn",
        10.99, 15.00, 45,
        "Eric Ries", "NXB Lao Động", "978-6044524765", 336,
        "Tiếng Việt", 2021,
        "Phương pháp xây dựng startup hiệu quả bằng cách học hỏi từ thất bại sớm và nhanh.",
        "https://via.placeholder.com/300x400/B45309/white?text=Lean+Startup",
        "sach-kinh-doanh", "startup,entrepreneurship,lean"
    ),
    (
        "Atomic Habits",
        14.99, 19.99, 90,
        "James Clear", "NXB Công Thương", "978-6041193260", 319,
        "Tiếng Việt", 2023,
        "Thói quen nhỏ tạo ra thay đổi lớn. Phương pháp khoa học để xây dựng thói quen tốt.",
        "https://via.placeholder.com/300x400/1D4ED8/white?text=Atomic+Habits",
        "sach-kinh-doanh", "habits,self improvement,productivity"
    ),
    (
        "Nhà Giả Kim",
        7.50, 10.00, 120,
        "Paulo Coelho", "NXB Hội Nhà Văn", "978-6040088290", 228,
        "Tiếng Việt", 2020,
        "Hành trình theo đuổi ước mơ của chàng trai trẻ Santiago - kiệt tác văn học thế giới.",
        "https://via.placeholder.com/300x400/7C3AED/white?text=Nha+Gia+Kim",
        "sach-van-hoc", "novel,philosophy,inspirational"
    ),
    (
        "Sapiens: Lược Sử Loài Người",
        16.99, 22.00, 55,
        "Yuval Noah Harari", "NXB Tri Thức", "978-6046685105", 500,
        "Tiếng Việt", 2022,
        "Hành trình 70.000 năm của loài người từ vượn người đến chúa tể Trái Đất.",
        "https://via.placeholder.com/300x400/065F46/white?text=Sapiens",
        "sach-van-hoc", "history,science,humanity"
    ),
    (
        "Đắc Nhân Tâm",
        8.99, 12.00, 200,
        "Dale Carnegie", "NXB Tổng Hợp TP.HCM", "978-6041049512", 320,
        "Tiếng Việt", 2021,
        "Bí quyết giao tiếp và tạo thiện cảm với mọi người. Sách best-seller mọi thời đại.",
        "https://via.placeholder.com/300x400/DC2626/white?text=Dac+Nhan+Tam",
        "sach-van-hoc", "psychology,communication,self help"
    ),
]

ELECTRONICS = [
    # (name, price, orig_price, stock, brand, model, specs, desc, image, cat_slug, tags)
    (
        "MacBook Air M2 13 inch",
        1149.00, 1299.00, 15,
        "Apple", "MBA-M2-2022",
        "Chip: Apple M2 | RAM: 8GB | SSD: 256GB | Màn hình: 13.6 inch Liquid Retina | Pin: 18h | Trọng lượng: 1.24kg",
        "Siêu phẩm laptop mỏng nhẹ với chip M2 mạnh mẽ, pin cực trâu và màn hình Liquid Retina đẹp sắc nét.",
        "https://store.storeimages.cdn-apple.com/4668/as-images.apple.com/is/macbook-air-midnight-select-20220606?wid=452&hei=420&fmt=jpeg",
        "laptop-pc", "laptop,apple,macbook,M2"
    ),
    (
        "Dell XPS 15 9530",
        1599.00, 1899.00, 8,
        "Dell", "XPS-15-9530",
        "CPU: Intel Core i7-13700H | RAM: 16GB DDR5 | SSD: 512GB NVMe | GPU: RTX 4060 | Màn hình: 15.6 inch OLED 3.5K",
        "Laptop cao cấp cho developer và nhà sáng tạo nội dung với màn hình OLED tuyệt đẹp.",
        "https://via.placeholder.com/400x300/1F2937/white?text=Dell+XPS+15",
        "laptop-pc", "laptop,dell,gaming,creator"
    ),
    (
        "ASUS ZenBook 14 OLED",
        849.00, 999.00, 20,
        "ASUS", "UX3402VA",
        "CPU: Intel Core i5-1340P | RAM: 16GB | SSD: 512GB | Màn hình: 14 inch 2.8K OLED 90Hz | Trọng lượng: 1.39kg",
        "Laptop OLED mỏng nhẹ, màu sắc rực rỡ, hiệu năng ổn định cho công việc hàng ngày.",
        "https://via.placeholder.com/400x300/374151/white?text=ASUS+ZenBook",
        "laptop-pc", "laptop,asus,OLED,ultrabook"
    ),
    (
        "iPhone 15 Pro Max 256GB",
        1199.00, 1399.00, 25,
        "Apple", "A3108",
        "Chip: A17 Pro | RAM: 8GB | Bộ nhớ: 256GB | Màn hình: 6.7 inch Super Retina XDR ProMotion | Camera: 48MP + 12MP + 12MP | Pin: 4422mAh",
        "Flagship iPhone với camera chuyên nghiệp, màn hình ProMotion 120Hz và hiệu năng hàng đầu.",
        "https://store.storeimages.cdn-apple.com/4668/as-images.apple.com/is/iphone-15-pro-max-black-titanium-select?wid=270&hei=556&fmt=png",
        "dien-thoai", "iphone,apple,smartphone,5G"
    ),
    (
        "Samsung Galaxy S24 Ultra",
        1099.00, 1299.00, 18,
        "Samsung", "SM-S928B",
        "Chip: Snapdragon 8 Gen 3 | RAM: 12GB | Bộ nhớ: 256GB | Màn hình: 6.8 inch Dynamic AMOLED 2X | Camera: 200MP | Bút S Pen",
        "Điện thoại Android cao cấp nhất 2024 với camera 200MP, bút S Pen và AI Galaxy.",
        "https://via.placeholder.com/300x600/1E3A5F/white?text=Galaxy+S24+Ultra",
        "dien-thoai", "samsung,android,smartphone,S Pen"
    ),
    (
        "Sony WH-1000XM5 - Tai nghe chống ồn",
        329.00, 399.00, 30,
        "Sony", "WH-1000XM5",
        "Driver: 30mm | Chống ồn ANC | Bluetooth 5.2 | Pin: 30h | Sạc nhanh: 3h dùng từ 3 phút sạc | Jack 3.5mm",
        "Tai nghe over-ear chống ồn hàng đầu thế giới với âm thanh Hi-Res và pin 30 tiếng.",
        "https://via.placeholder.com/400x400/111827/white?text=Sony+WH-1000XM5",
        "thiet-bi-am-thanh", "headphone,sony,ANC,bluetooth"
    ),
    (
        "JBL Charge 5 - Loa Bluetooth",
        149.99, 189.99, 40,
        "JBL", "CHARGE5",
        "Công suất: 40W | Pin: 20h | Chống nước IP67 | Bluetooth 5.1 | Powerbank cho điện thoại | Bass mạnh",
        "Loa di động chống nước IP67, âm bass mạnh, pin 20 tiếng và có thể sạc điện thoại.",
        "https://via.placeholder.com/400x300/16A34A/white?text=JBL+Charge+5",
        "thiet-bi-am-thanh", "speaker,JBL,bluetooth,waterproof"
    ),
    (
        "iPad Pro M4 11 inch WiFi 256GB",
        999.00, 1099.00, 12,
        "Apple", "MVV93ZA/A",
        "Chip: Apple M4 | RAM: 8GB | SSD: 256GB | Màn hình: 11 inch Ultra Retina XDR OLED | Camera: 12MP | Face ID",
        "iPad mạnh nhất từ trước đến nay với màn hình OLED Ultra Retina XDR và chip M4.",
        "https://via.placeholder.com/400x300/4F46E5/white?text=iPad+Pro+M4",
        "dien-thoai", "ipad,apple,tablet,M4"
    ),
]

BOOKS_EXTRA = [
    (
        "JavaScript: The Good Parts",
        16.99, 22.00, 40,
        "Douglas Crockford", "O'Reilly Media", "978-0596517748", 172,
        "English", 2008,
        "Khám phá những phần tinh tuý nhất của JavaScript - ngôn ngữ lập trình web phổ biến nhất thế giới.",
        "https://m.media-amazon.com/images/I/5131OWtQRaL._SX379_BO1,204,203,200_.jpg",
        "sach-lap-trinh", "javascript,web,programming,frontend"
    ),
    (
        "You Don't Know JS: Scope and Closures",
        14.50, 19.99, 55,
        "Kyle Simpson", "O'Reilly Media", "978-1491904404", 98,
        "English", 2014,
        "Đào sâu vào scope, closures và hoisting trong JavaScript — kiến thức nền tảng mọi JS developer cần nắm.",
        "https://via.placeholder.com/300x400/F59E0B/white?text=YDKJS",
        "sach-lap-trinh", "javascript,scope,closure,advanced"
    ),
    (
        "Dune - Xứ Cát",
        13.99, 18.00, 65,
        "Frank Herbert", "NXB Trẻ", "978-6041204652", 896,
        "Tiếng Việt", 2023,
        "Kiệt tác khoa học viễn tưởng vĩ đại nhất mọi thời đại. Hành trình của Paul Atreides trên hành tinh Arrakis.",
        "https://via.placeholder.com/300x400/92400E/white?text=Dune",
        "sach-van-hoc", "sci-fi,novel,epic,fantasy"
    ),
    (
        "Số Đỏ",
        6.99, 10.00, 150,
        "Vũ Trọng Phụng", "NXB Hội Nhà Văn", "978-6040201843", 312,
        "Tiếng Việt", 2021,
        "Kiệt tác trào phúng Việt Nam thế kỷ XX. Câu chuyện Xuân Tóc Đỏ leo lên đỉnh cao xã hội bằng sự vô lại.",
        "https://via.placeholder.com/300x400/065F46/white?text=So+Do",
        "sach-van-hoc", "văn học việt,trào phúng,cổ điển"
    ),
    (
        "Thinking in Systems",
        19.99, 27.00, 30,
        "Donella Meadows", "Chelsea Green", "978-1603580557", 218,
        "English", 2008,
        "Nhập môn tư duy hệ thống — công cụ mạnh mẽ để giải quyết các vấn đề phức tạp trong kinh doanh và cuộc sống.",
        "https://via.placeholder.com/300x400/1E40AF/white?text=Systems",
        "sach-kinh-doanh", "systems thinking,management,complexity"
    ),
    (
        "Deep Work",
        15.99, 21.00, 70,
        "Cal Newport", "Grand Central Publishing", "978-1455586691", 304,
        "Tiếng Việt", 2022,
        "Bí quyết tập trung cao độ trong thời đại đầy xao lãng. Phương pháp làm việc của những thiên tài hiện đại.",
        "https://via.placeholder.com/300x400/7C3AED/white?text=Deep+Work",
        "sach-kinh-doanh", "productivity,focus,career,deep work"
    ),
    (
        "The Lean Startup",
        11.99, 16.00, 50,
        "Eric Ries", "Crown Business", "978-0307887894", 336,
        "English", 2011,
        "Phương pháp khởi nghiệp tinh gọn — xây dựng startup thành công bằng cách thử nghiệm liên tục và học hỏi nhanh.",
        "https://via.placeholder.com/300x400/16A34A/white?text=Lean+Startup",
        "sach-kinh-doanh", "startup,lean,entrepreneurship,build"
    ),
]

ELECTRONICS_EXTRA = [
    (
        "Apple AirPods Pro 2nd Generation",
        249.00, 299.00, 35,
        "Apple", "MTJV3ZA/A",
        "Driver: Custom Apple | ANC chủ động H2 chip | Transparency mode | Bluetooth 5.3 | Pin: 6h (30h với hộp) | Chống nước IPX4 | Spatial Audio",
        "Tai nghe TWS cao cấp nhất của Apple với chip H2, ANC tốt nhất phân khúc và Spatial Audio 3D tuyệt vời.",
        "https://via.placeholder.com/400x400/1F2937/white?text=AirPods+Pro+2",
        "thiet-bi-am-thanh", "airpods,apple,TWS,ANC,bluetooth"
    ),
    (
        "Xiaomi Redmi Note 13 Pro 256GB",
        329.00, 399.00, 45,
        "Xiaomi", "2312DRA50G",
        "Chip: Dimensity 7200 Ultra | RAM: 12GB | Bộ nhớ: 256GB | Màn hình: 6.67 inch AMOLED 120Hz | Camera: 200MP | Pin: 5100mAh sạc 67W",
        "Điện thoại tầm trung camera 200MP đỉnh cao, màn hình AMOLED 120Hz mượt mà, pin khủng 5100mAh.",
        "https://via.placeholder.com/300x600/DC2626/white?text=Redmi+Note+13+Pro",
        "dien-thoai", "xiaomi,android,smartphone,midrange"
    ),
    (
        "Logitech MX Master 3S",
        99.99, 119.99, 50,
        "Logitech", "910-006561",
        "Sensor: 8000 DPI | Kết nối: Bluetooth + USB Receiver | Pin: 70 ngày | Scroll MagSpeed | Ergonomic design | Multi-device",
        "Chuột không dây cao cấp cho developer, thiết kế ergonomic, cuộn MagSpeed siêu mượt, kết nối 3 thiết bị.",
        "https://via.placeholder.com/400x300/374151/white?text=MX+Master+3S",
        "phu-kien", "mouse,logitech,wireless,ergonomic,productivity"
    ),
    (
        "Samsung 27-inch 4K UHD Monitor",
        399.00, 499.00, 20,
        "Samsung", "LS27B800PXEXXV",
        "Kích thước: 27 inch | Độ phân giải: 4K UHD 3840x2160 | Tấm nền: IPS | Tần số: 60Hz | Cổng: HDMI 2.0 x2 + USB-C | HDR10",
        "Màn hình 4K IPS 27 inch cho đồ họa và lập trình, màu sắc chính xác, hỗ trợ HDR10 và USB-C.",
        "https://via.placeholder.com/500x350/1E3A5F/white?text=Samsung+4K+Monitor",
        "phu-kien", "monitor,samsung,4K,UHD,display"
    ),
    (
        "Bàn phím cơ Keychron K2 Pro",
        89.99, 109.99, 38,
        "Keychron", "K2-PRO-B",
        "Layout: 75% | Switch: Gateron G Pro Red | Hotswap | Bluetooth 5.1 + USB-C | RGB backlight | Mac/Windows compatible | Nhôm frame",
        "Bàn phím cơ layout 75% hotswap, switch Gateron mượt mà, frame nhôm cao cấp, kết nối đa thiết bị.",
        "https://via.placeholder.com/500x300/D97706/white?text=Keychron+K2+Pro",
        "phu-kien", "keyboard,mechanical,keychron,hotswap,RGB"
    ),
]

FASHION_EXTRA = [
    (
        "Áo Hoodie Nam Oversize Unisex",
        39.99, 55.00, 80,
        "S,M,L,XL,XXL,3XL", "Đen, Trắng, Xám, Kem, Nâu đất", "100% Cotton Heavyweight 380gsm",
        "Áo hoodie oversize unisex chất cotton dày dặn, form rộng thoải mái phong cách streetwear Hàn Quốc.",
        "https://via.placeholder.com/400x500/374151/white?text=Hoodie+Oversize",
        "ao-nam", "hoodie,oversize,unisex,streetwear,cotton"
    ),
    (
        "Giày Nike Air Force 1 Low White",
        110.00, 130.00, 60,
        "36,37,38,39,40,41,42,43,44", "Trắng, Đen, Đen/Trắng", "Da tổng hợp cao cấp",
        "Giày sneaker cổ điển huyền thoại Nike Air Force 1 Low, đế Air đàn hồi tốt, phù hợp mọi phong cách.",
        "https://via.placeholder.com/500x350/F3F4F6/374151?text=Nike+AF1",
        "giay-dep", "nike,sneaker,air force 1,classic,white"
    ),
    (
        "Giày Adidas Stan Smith",
        95.00, 115.00, 45,
        "36,37,38,39,40,41,42,43", "Trắng/Xanh lá, Trắng/Đen, Trắng/Hồng", "Da tự nhiên",
        "Giày sneaker da thật Adidas Stan Smith - biểu tượng thời trang 50 năm, thiết kế minimal tinh tế.",
        "https://via.placeholder.com/500x350/ECFDF5/065F46?text=Stan+Smith",
        "giay-dep", "adidas,sneaker,stan smith,leather,classic"
    ),
    (
        "Túi Tote Canvas Minimalist",
        24.99, 35.00, 90,
        "One Size", "Đen, Kem, Xanh navy, Đỏ đô", "Canvas 100% cotton dày 12oz",
        "Túi tote canvas unisex dung tích lớn, phong cách minimalist, có túi trong tiện lợi, bền theo năm tháng.",
        "https://via.placeholder.com/400x500/FEF3C7/92400E?text=Canvas+Tote",
        "tui-xach", "túi tote,canvas,unisex,minimalist,daily"
    ),
    (
        "Ba Lô Laptop Samsonite Cityscape",
        79.99, 99.99, 35,
        "One Size", "Đen, Xám, Navy", "Nylon cao cấp chống nước",
        "Ba lô laptop 15.6 inch thương hiệu Samsonite, ngăn đệm laptop dày, chống nước, phù hợp đi làm và du lịch.",
        "https://via.placeholder.com/400x500/1F2937/white?text=Samsonite+Backpack",
        "tui-xach", "ba lô,samsonite,laptop bag,travel,waterproof"
    ),
]

FASHION = [
    # (name, price, orig_price, stock, sizes, colors, material, desc, image, cat_slug, tags)
    (
        "Áo Sơ Mi Nam Dài Tay Oxford Premium",
        29.99, 45.00, 60,
        "S,M,L,XL,XXL", "Trắng, Xanh nhạt, Xanh navy, Xám", "100% Cotton Oxford 120s",
        "Áo sơ mi nam cao cấp chất liệu cotton Oxford mềm mại, form slim fit hiện đại, phù hợp đi làm và sự kiện.",
        "https://via.placeholder.com/400x500/F3F4F6/374151?text=Ao+So+Mi+Nam",
        "ao-nam", "sơ mi,nam,oxford,formal"
    ),
    (
        "Áo Thun Nam Polo Ralph Lauren",
        49.99, 75.00, 80,
        "S,M,L,XL", "Đỏ, Trắng, Đen, Xanh lá, Vàng", "100% Pima Cotton",
        "Áo polo nam thương hiệu Ralph Lauren chính hãng, chất cotton Pima mềm mại, logo thêu tay tinh tế.",
        "https://via.placeholder.com/400x500/DC2626/white?text=Polo+Ralph+Lauren",
        "ao-nam", "polo,nam,ralph lauren,casual"
    ),
    (
        "Áo Khoác Bomber Nam Uniqlo",
        59.99, 79.99, 45,
        "S,M,L,XL,XXL", "Đen, Olive, Navy", "Polyester cao cấp, lót fleece",
        "Áo khoác bomber nam Uniqlo giữ ấm tốt, nhẹ, chống gió. Thiết kế hiện đại phù hợp mùa thu đông.",
        "https://via.placeholder.com/400x500/1F2937/white?text=Bomber+Jacket",
        "ao-nam", "áo khoác,bomber,nam,Uniqlo"
    ),
    (
        "Quần Jean Nam Levi's 511 Slim Fit",
        69.99, 89.99, 55,
        "29/30,30/30,31/30,32/30,32/32,33/30,34/30", "Xanh đậm, Xanh nhạt, Đen", "98% Cotton 2% Elastane",
        "Quần jean Levi's 511 slim fit classic, form dáng hiện đại, co giãn tốt, bền đẹp theo năm tháng.",
        "https://via.placeholder.com/400x500/1E3A5F/white?text=Levis+511",
        "quan-vay", "quần jean,levi's,nam,slim fit"
    ),
    (
        "Váy Maxi Hoa Nữ Zara",
        39.99, 59.99, 35,
        "XS,S,M,L,XL", "Đen hoa trắng, Trắng hoa đỏ, Xanh hoa vàng", "Viscose cao cấp",
        "Váy maxi nữ phong cách boho chic, chất liệu viscose mềm mại, phù hợp dạo phố và du lịch biển.",
        "https://via.placeholder.com/400x600/7C3AED/white?text=Vay+Maxi+Zara",
        "quan-vay", "váy,nữ,maxi,zara,boho"
    ),
    (
        "Quần Tây Nam Ống Suông Business",
        45.00, 65.00, 40,
        "28,29,30,31,32,33,34", "Đen, Xám, Navy, Nâu", "65% Polyester 35% Viscose",
        "Quần tây nam ống suông thanh lịch, phù hợp môi trường văn phòng và sự kiện chuyên nghiệp.",
        "https://via.placeholder.com/400x500/374151/white?text=Quan+Tay+Nam",
        "quan-vay", "quần tây,nam,formal,office"
    ),
]


class Command(BaseCommand):
    help = 'Seed product catalogue (categories + books + electronics + fashion)'

    def handle(self, *args, **options):
        self.stdout.write(self.style.HTTP_INFO('\n── Seeding Categories ──────────────────'))
        cat_map = {}
        for name, slug, desc in CATEGORIES:
            obj, created = CategoryModel.objects.get_or_create(
                slug=slug,
                defaults={'name': name, 'description': desc},
            )
            cat_map[slug] = obj
            mark = 'create' if created else 'skip  '
            self.stdout.write(f'  {mark}  {name}')

        self.stdout.write(self.style.HTTP_INFO('\n── Seeding Books ───────────────────────'))
        for row in BOOKS:
            (name, price, orig, stock, author, pub, isbn, pages, lang, year,
             desc, img, cat_slug, tags) = row
            author_obj, _ = AuthorModel.objects.get_or_create(name=author)
            publisher_obj, _ = PublisherModel.objects.get_or_create(name=pub)
            origin = 'Vietnam' if 'Tiếng Việt' in lang else 'USA'
            obj, created = BookModel.objects.get_or_create(
                isbn=isbn or name[:40],
                defaults=dict(
                    name=name,
                    price=price,
                    original_price=orig,
                    stock=stock,
                    description=desc,
                    image_url=img,
                    tags=tags,
                    is_active=True,
                    is_featured=True,
                    status=DomainStatus.SELLING.value,
                    category=cat_map.get(cat_slug),
                    author=author_obj,
                    publisher=publisher_obj,
                    isbn=isbn,
                    pages=pages,
                    language=lang,
                    publish_year=year,
                    pub_date=str(year),
                    origin=origin,
                ),
            )
            mark = self.style.SUCCESS('create') if created else '  skip  '
            self.stdout.write(f'  {mark}  {name[:55]}')

        self.stdout.write(self.style.HTTP_INFO('\n── Seeding Electronics ─────────────────'))
        for row in ELECTRONICS:
            (name, price, orig, stock, brand, model, specs,
             desc, img, cat_slug, tags) = row
            brand_obj, _ = BrandModel.objects.get_or_create(name=brand)
            obj, created = ElectronicModel.objects.get_or_create(
                model_number=model,
                defaults=dict(
                    name=name,
                    price=price,
                    original_price=orig,
                    stock=stock,
                    description=desc,
                    image_url=img,
                    tags=tags,
                    is_active=True,
                    is_featured=True,
                    status=DomainStatus.SELLING.value,
                    category=cat_map.get(cat_slug),
                    brand=brand_obj,
                    model=model,
                    specs=specs,
                    warranty_period=datetime.date.today() + datetime.timedelta(days=365),
                    condition='New',
                    voltage=5.0,
                ),
            )
            mark = self.style.SUCCESS('create') if created else '  skip  '
            self.stdout.write(f'  {mark}  {name[:55]}')

        self.stdout.write(self.style.HTTP_INFO('\n── Seeding Fashion ─────────────────────'))
        for row in FASHION + FASHION_EXTRA:
            (name, price, orig, stock, sizes, colors, material,
             desc, img, cat_slug, tags) = row
            brand_name = None
            for key in ['Nike', 'Adidas', 'Uniqlo', 'Zara', 'Ralph Lauren', 'Samsonite']:
                if key.lower() in name.lower():
                    brand_name = key
                    break
            brand_obj = None
            if brand_name:
                brand_obj, _ = BrandModel.objects.get_or_create(name=brand_name)

            material_value = 'Other'
            if 'cotton' in material.lower():
                material_value = 'Cotton'
            elif 'polyester' in material.lower():
                material_value = 'Polyester'
            elif 'leather' in material.lower() or 'da' in material.lower():
                material_value = 'Leather'

            obj, created = FashionModel.objects.get_or_create(
                name=name,
                defaults=dict(
                    price=price,
                    original_price=orig,
                    stock=stock,
                    description=desc,
                    image_url=img,
                    tags=tags,
                    is_active=True,
                    is_featured=True,
                    status=DomainStatus.SELLING.value,
                    category=cat_map.get(cat_slug),
                    brand=brand_obj,
                    sizes=sizes,
                    colors=colors,
                    material=material_value,
                    size='M',
                    gender='Unisex',
                    season='All',
                ),
            )
            mark = self.style.SUCCESS('create') if created else '  skip  '
            self.stdout.write(f'  {mark}  {name[:55]}')

        self.stdout.write(self.style.HTTP_INFO('\n── Seeding Extra Books ─────────────────'))
        for row in BOOKS_EXTRA:
            (name, price, orig, stock, author, pub, isbn, pages, lang, year,
             desc, img, cat_slug, tags) = row
            author_obj, _ = AuthorModel.objects.get_or_create(name=author)
            publisher_obj, _ = PublisherModel.objects.get_or_create(name=pub)
            origin = 'Vietnam' if 'Tiếng Việt' in lang else 'USA'
            obj, created = BookModel.objects.get_or_create(
                isbn=isbn or name[:40],
                defaults=dict(
                    name=name,
                    price=price,
                    original_price=orig,
                    stock=stock,
                    description=desc,
                    image_url=img,
                    tags=tags,
                    is_active=True,
                    is_featured=True,
                    status=DomainStatus.SELLING.value,
                    category=cat_map.get(cat_slug),
                    author=author_obj,
                    publisher=publisher_obj,
                    isbn=isbn,
                    pages=pages,
                    language=lang,
                    publish_year=year,
                    pub_date=str(year),
                    origin=origin,
                ),
            )
            mark = self.style.SUCCESS('create') if created else '  skip  '
            self.stdout.write(f'  {mark}  {name[:55]}')

        self.stdout.write(self.style.HTTP_INFO('\n── Seeding Extra Electronics ───────────'))
        for row in ELECTRONICS_EXTRA:
            (name, price, orig, stock, brand, model, specs,
             desc, img, cat_slug, tags) = row
            brand_obj, _ = BrandModel.objects.get_or_create(name=brand)
            obj, created = ElectronicModel.objects.get_or_create(
                model_number=model,
                defaults=dict(
                    name=name,
                    price=price,
                    original_price=orig,
                    stock=stock,
                    description=desc,
                    image_url=img,
                    tags=tags,
                    is_active=True,
                    is_featured=True,
                    status=DomainStatus.SELLING.value,
                    category=cat_map.get(cat_slug),
                    brand=brand_obj,
                    model=model,
                    specs=specs,
                    warranty_period=datetime.date.today() + datetime.timedelta(days=365),
                    condition='New',
                    voltage=5.0,
                ),
            )
            mark = self.style.SUCCESS('create') if created else '  skip  '
            self.stdout.write(f'  {mark}  {name[:55]}')

        self.stdout.write(self.style.HTTP_INFO('\n── Seeding Bulk Demo Products ──────────'))
        book_category = cat_map.get('sach-lap-trinh') or next(iter(cat_map.values()))
        fashion_category = cat_map.get('ao-nam') or next(iter(cat_map.values()))
        electronic_category = cat_map.get('dien-thoai') or next(iter(cat_map.values()))

        generic_brand, _ = BrandModel.objects.get_or_create(name='Generic')
        generic_author, _ = AuthorModel.objects.get_or_create(name='Seed Author')
        generic_publisher, _ = PublisherModel.objects.get_or_create(name='Seed Publisher')

        created_count = 0

        # 20 books
        for i in range(1, 21):
            name = f"Seed Book {i:02d}"
            isbn = f"SEED-BOOK-{i:03d}"
            obj, created = BookModel.objects.get_or_create(
                isbn=isbn,
                defaults=dict(
                    name=name,
                    price=100000 + i * 1000,
                    original_price=120000 + i * 1000,
                    stock=50,
                    description=f"Demo seeded book #{i}",
                    image_url="https://via.placeholder.com/300x400/0F172A/FFFFFF?text=Seed+Book",
                    tags="seed,book",
                    is_active=True,
                    is_featured=False,
                    status=DomainStatus.SELLING.value,
                    category=book_category,
                    author=generic_author,
                    publisher=generic_publisher,
                    pages=200 + i,
                    language='English',
                    publish_year=2024,
                    pub_date='2024',
                    origin='USA',
                ),
            )
            if created:
                created_count += 1

        # 15 electronics
        for i in range(1, 16):
            name = f"Seed Electronic {i:02d}"
            model_number = f"SEED-ELEC-{i:03d}"
            obj, created = ElectronicModel.objects.get_or_create(
                model_number=model_number,
                defaults=dict(
                    name=name,
                    price=1500000 + i * 10000,
                    original_price=1700000 + i * 10000,
                    stock=20,
                    description=f"Demo seeded electronic #{i}",
                    image_url="https://via.placeholder.com/400x300/1E293B/FFFFFF?text=Seed+Electronic",
                    tags="seed,electronic",
                    is_active=True,
                    is_featured=False,
                    status=DomainStatus.SELLING.value,
                    category=electronic_category,
                    brand=generic_brand,
                    model=name,
                    specs="CPU: Demo | RAM: 8GB | Storage: 256GB",
                    warranty_period=datetime.date.today() + datetime.timedelta(days=365),
                    condition='New',
                    voltage=5.0,
                ),
            )
            if created:
                created_count += 1

        # 15 fashion
        for i in range(1, 16):
            name = f"Seed Fashion {i:02d}"
            obj, created = FashionModel.objects.get_or_create(
                name=name,
                defaults=dict(
                    price=350000 + i * 5000,
                    original_price=420000 + i * 5000,
                    stock=40,
                    description=f"Demo seeded fashion item #{i}",
                    image_url="https://via.placeholder.com/400x500/374151/FFFFFF?text=Seed+Fashion",
                    tags="seed,fashion",
                    is_active=True,
                    is_featured=False,
                    status=DomainStatus.SELLING.value,
                    category=fashion_category,
                    brand=generic_brand,
                    sizes="S,M,L,XL",
                    colors="Black,White",
                    material='Cotton',
                    size='M',
                    gender='Unisex',
                    season='All',
                ),
            )
            if created:
                created_count += 1

        self.stdout.write(self.style.SUCCESS(
            f"\nBulk seed done: {created_count} items created."
        ))

        total = BookModel.objects.count() + ElectronicModel.objects.count() + FashionModel.objects.count()
        self.stdout.write(self.style.SUCCESS(
            f'\nDone! {len(CATEGORIES)} categories, {total} products seeded.\n'
        ))
