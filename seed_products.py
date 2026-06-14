from app.models import (
    CategoryModel, BrandModel, AuthorModel, PublisherModel,
    BookModel, FashionModel, ElectronicModel,
)

cat_book   = CategoryModel.objects.create(name='Sach',        description='Tat ca loai sach')
cat_elec   = CategoryModel.objects.create(name='Dien tu',     description='Thiet bi dien tu')
cat_fash   = CategoryModel.objects.create(name='Thoi trang',  description='Quan ao va phu kien')
cat_tech   = CategoryModel.objects.create(name='Lap trinh',   description='Sach lap trinh', parent=cat_book)
cat_novel  = CategoryModel.objects.create(name='Tieu thuyet', description='Truyen & tieu thuyet', parent=cat_book)
cat_phone  = CategoryModel.objects.create(name='Dien thoai',  description='Smartphone', parent=cat_elec)
cat_laptop = CategoryModel.objects.create(name='Laptop',      description='May tinh xach tay', parent=cat_elec)

brand_apple  = BrandModel.objects.create(name='Apple',   country='USA',     description='Apple Inc.')
brand_samsung= BrandModel.objects.create(name='Samsung', country='Korea',   description='Samsung Electronics')
brand_nike   = BrandModel.objects.create(name='Nike',    country='USA',     description='Just Do It')
brand_adidas = BrandModel.objects.create(name='Adidas',  country='Germany', description='Impossible is Nothing')
brand_uniqlo = BrandModel.objects.create(name='Uniqlo',  country='Japan',   description='Made for All')

author_robert = AuthorModel.objects.create(name='Robert C. Martin', bio='Author of Clean Code')
author_tolkien= AuthorModel.objects.create(name='J.R.R. Tolkien',   bio='Author of The Lord of the Rings')
author_nguyen = AuthorModel.objects.create(name='Nguyen Nhat Anh',  bio='Nha van Viet Nam noi tieng')
author_knuth  = AuthorModel.objects.create(name='Donald Knuth',     bio='Computer Scientist, author of TAOCP')

pub_oreilly = PublisherModel.objects.create(name='OReilly Media', address='Sebastopol, CA, USA')
pub_nxbtre  = PublisherModel.objects.create(name='NXB Tre',       address='TP. Ho Chi Minh, Viet Nam')

BookModel.objects.create(
    name='Clean Code Agile Software',
    price=350000, original_price=420000, import_price=200000,
    stock=50, status='SELLING', origin='USA',
    description='Cuon sach kinh dien ve viet code sach, de doc va bao tri. Bat buoc cho moi lap trinh vien.',
    image_url='https://m.media-amazon.com/images/I/51E2055ZGUL._SY342_.jpg',
    tags='clean code,programming,software engineering',
    is_active=True, is_featured=True,
    category=cat_tech, author=author_robert, publisher=pub_oreilly,
    isbn='9780132350884', language='English', pages=431, publish_year=2008, format='Bi mem',
)
BookModel.objects.create(
    name='The Hobbit Tolkien Classic',
    price=180000, original_price=220000, import_price=90000,
    stock=30, status='SELLING', origin='USA',
    description='Cau chuyen phieu luu cua Bilbo Baggins trong the gioi Middle-earth huyen bi.',
    image_url='https://m.media-amazon.com/images/I/710+HcoP38L._SY342_.jpg',
    tags='fantasy,novel,tolkien',
    is_active=True, is_featured=False,
    category=cat_novel, author=author_tolkien, publisher=pub_oreilly,
    isbn='9780547928227', language='English', pages=304, publish_year=1937, format='Bi mem',
)
BookModel.objects.create(
    name='Toi Thay Hoa Vang Tren Co Xanh',
    price=95000, original_price=110000, import_price=50000,
    stock=100, status='SELLING', origin='Vietnam',
    description='Cau chuyen tuoi tho day cam xuc cua hai anh em Thieu va Tuong o lang que Viet Nam.',
    image_url='https://cdn0.fahasa.com/media/catalog/product/i/m/image_194630.jpg',
    tags='vietnam,novel,tuoi-tho',
    is_active=True, is_featured=True,
    category=cat_novel, author=author_nguyen, publisher=pub_nxbtre,
    isbn='9786041017849', language='Vietnamese', pages=248, publish_year=2010, format='Bi mem',
)
BookModel.objects.create(
    name='The Art of Computer Programming Vol1',
    price=680000, original_price=750000, import_price=400000,
    stock=15, status='SELLING', origin='USA',
    description='Bo sach kinh dien cua Donald Knuth ve thuat toan va lap trinh may tinh.',
    image_url='https://m.media-amazon.com/images/I/41kI1dxXGfL._SY342_.jpg',
    tags='algorithms,computer science,programming',
    is_active=True, is_featured=False,
    category=cat_tech, author=author_knuth, publisher=pub_oreilly,
    isbn='9780201896831', language='English', pages=672, publish_year=1997, format='Bi cung',
)

ElectronicModel.objects.create(
    name='iPhone 15 Pro Max 256GB',
    price=28990000, original_price=31990000, import_price=22000000,
    stock=20, status='SELLING', origin='USA',
    description='iPhone 15 Pro Max voi chip A17 Pro manh me, camera 48MP, man hinh 6.7 inch.',
    image_url='https://cdn.tgdd.vn/Products/Images/42/289700/iphone-15-pro-max-black-thumbnails.jpg',
    tags='iphone,smartphone,apple',
    is_active=True, is_featured=True,
    category=cat_phone, brand=brand_apple,
    model='iPhone 15 Pro Max', model_number='A3108',
    specs='Chip: A17 Pro | RAM: 8GB | Storage: 256GB | Camera: 48MP',
    warranty_period='2026-05-11', condition='New', voltage=5.0,
)
ElectronicModel.objects.create(
    name='Samsung Galaxy S24 Ultra 512GB',
    price=24990000, original_price=27990000, import_price=19000000,
    stock=15, status='SELLING', origin='Korea',
    description='Galaxy S24 Ultra voi but S Pen, camera 200MP, man hinh Dynamic AMOLED 2X 6.8 inch.',
    image_url='https://cdn.tgdd.vn/Products/Images/42/318786/samsung-galaxy-s24-ultra-titanium-black-thumb-600x600.jpg',
    tags='samsung,smartphone,galaxy',
    is_active=True, is_featured=True,
    category=cat_phone, brand=brand_samsung,
    model='Galaxy S24 Ultra', model_number='SM-S928B',
    specs='Chip: Snapdragon 8 Gen 3 | RAM: 12GB | Storage: 512GB | Camera: 200MP',
    warranty_period='2026-05-11', condition='New', voltage=5.0,
)
ElectronicModel.objects.create(
    name='MacBook Air M2 8GB 256GB',
    price=26990000, original_price=28990000, import_price=20000000,
    stock=10, status='SELLING', origin='USA',
    description='MacBook Air voi chip M2 sieu nhanh, man hinh Liquid Retina 13.6 inch, pin 18 gio.',
    image_url='https://cdn.tgdd.vn/Products/Images/44/289612/apple-macbook-air-m2-2022-midnight-thumb-600x600.jpg',
    tags='macbook,laptop,apple,m2',
    is_active=True, is_featured=True,
    category=cat_laptop, brand=brand_apple,
    model='MacBook Air M2', model_number='MLXW3SA/A',
    specs='Chip: Apple M2 | RAM: 8GB | SSD: 256GB | Display: 13.6 inch | Battery: 18h',
    warranty_period='2026-05-11', condition='New', voltage=30.0,
)
ElectronicModel.objects.create(
    name='Samsung Galaxy Tab S9 FE 128GB',
    price=8990000, original_price=9990000, import_price=6500000,
    stock=25, status='SELLING', origin='Korea',
    description='May tinh bang Samsung Galaxy Tab S9 FE man hinh 10.9 inch, chip Exynos 1380.',
    image_url='https://cdn.tgdd.vn/Products/Images/522/317333/samsung-galaxy-tab-s9-fe-gray-thumb-600x600.jpg',
    tags='samsung,tablet,galaxy',
    is_active=True, is_featured=False,
    category=cat_elec, brand=brand_samsung,
    model='Galaxy Tab S9 FE', model_number='SM-X510',
    specs='Chip: Exynos 1380 | RAM: 6GB | Storage: 128GB | Battery: 8000mAh',
    warranty_period='2026-05-11', condition='New', voltage=15.0,
)

FashionModel.objects.create(
    name='Nike Air Force 1 Low White',
    price=2350000, original_price=2700000, import_price=1500000,
    stock=60, status='SELLING', origin='USA',
    description='Giay Nike Air Force 1 co thap mau trang kinh dien, de Air cushion em ai, phu hop moi phong cach.',
    image_url='https://static.nike.com/a/images/c_limit,w_592,f_auto/t_product_v1/e6da41fa-1be4-4ce5-b89c-22be4f1f02d4/air-force-1-07-shoes-WrLlWX.png',
    tags='nike,sneaker,shoes,airforce1',
    is_active=True, is_featured=True,
    category=cat_fash, brand=brand_nike,
    sizes='38,39,40,41,42,43,44', colors='White,Black',
    size='M', material='Leather', gender='Unisex', season='All',
)
FashionModel.objects.create(
    name='Adidas Ultraboost 22 Running Shoes',
    price=3200000, original_price=3800000, import_price=2000000,
    stock=40, status='SELLING', origin='Germany',
    description='Giay chay bo Adidas Ultraboost 22 de Boost sieu dan hoi, upper Primeknit thoang khi.',
    image_url='https://assets.adidas.com/images/w_600,f_auto,q_auto/GY1344_9366/Ultraboost_22_Shoes_Black.jpg',
    tags='adidas,running,ultraboost,shoes',
    is_active=True, is_featured=False,
    category=cat_fash, brand=brand_adidas,
    sizes='39,40,41,42,43,44,45', colors='Black,White,Blue',
    size='M', material='Polyester', gender='Male', season='All',
)
FashionModel.objects.create(
    name='Uniqlo Ultra Light Down Jacket',
    price=1290000, original_price=1590000, import_price=800000,
    stock=80, status='SELLING', origin='Japan',
    description='Ao phao sieu nhe Uniqlo co the gap lai gon gang, giu am tot trong mua lanh.',
    image_url='https://image.uniqlo.com/UQ/ST3/vn/imagesgoods/449220/item/vngoods_09_449220.jpg',
    tags='uniqlo,jacket,winter,lightweight',
    is_active=True, is_featured=True,
    category=cat_fash, brand=brand_uniqlo,
    sizes='XS,S,M,L,XL,XXL', colors='Black,Navy,Red,Green',
    size='M', material='Polyester', gender='Unisex', season='Winter',
)
FashionModel.objects.create(
    name='Nike Dri-FIT Training T-Shirt',
    price=650000, original_price=790000, import_price=350000,
    stock=120, status='SELLING', origin='Vietnam',
    description='Ao thun the thao Nike Dri-FIT thoang khi, tham hut mo hoi tot, phu hop tap luyen.',
    image_url='https://static.nike.com/a/images/t_PDP_1728_v1/f_auto,q_auto:eco/lzh6jqjnmqr8r4xzoqtg/dri-fit-training-t-shirt.png',
    tags='nike,tshirt,sport,dri-fit',
    is_active=True, is_featured=False,
    category=cat_fash, brand=brand_nike,
    sizes='S,M,L,XL,XXL', colors='Black,White,Grey,Blue',
    size='M', material='Polyester', gender='Male', season='All',
)

print('Seeded OK: 4 books + 4 electronics + 4 fashion = 12 products')
