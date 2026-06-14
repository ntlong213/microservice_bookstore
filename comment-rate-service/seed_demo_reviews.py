"""Seed natural demo product reviews.

Run:
    python manage.py shell < seed_demo_reviews.py

The script is idempotent per product/slot by deterministic user_id, so reruns
update existing seeded reviews instead of duplicating them.
"""
import os
import uuid

import django
import requests

django.setup()

from app.models import Comment


PRODUCT_SERVICE_URL = os.environ.get("PRODUCT_SERVICE_URL", "http://product-service:8000")
REVIEW_NAMESPACE = uuid.uuid5(uuid.NAMESPACE_DNS, "quickmall-demo-reviews")

CUSTOMERS = [
    "minh_anh",
    "hoang_nam",
    "thu_trang",
    "bao_ngoc",
    "quang_huy",
    "mai_linh",
    "duc_anh",
    "lan_chi",
    "gia_bao",
    "phuong_thao",
    "ngoc_han",
    "tuan_kiet",
]

GENERAL_REVIEWS = {
    5: [
        "Sản phẩm đúng mô tả, dùng rất hài lòng. Shop đóng gói cẩn thận, sẽ ủng hộ tiếp.",
        "Mình nhận hàng nhanh hơn dự kiến, chất lượng vượt mong đợi trong tầm giá.",
        "Trải nghiệm mua khá tốt, sản phẩm đẹp và dùng ổn định từ lúc nhận đến giờ.",
    ],
    4: [
        "Giá cả hợp lý, chất lượng ổn. Có vài điểm nhỏ chưa hoàn hảo nhưng tổng thể đáng mua.",
        "Sản phẩm dùng tốt, giao hàng nhanh. Nếu đóng gói kỹ hơn chút nữa thì rất ổn.",
        "Mua thử nhưng khá hài lòng, phù hợp nhu cầu sử dụng hằng ngày.",
    ],
    3: [
        "Sản phẩm ở mức tạm ổn, dùng được nhưng chưa thật sự nổi bật như kỳ vọng.",
        "Chất lượng chấp nhận được trong tầm giá, giao hàng bình thường.",
        "Nhận hàng đúng mẫu, nhưng trải nghiệm thực tế chỉ ở mức trung bình.",
    ],
    2: [
        "Sản phẩm dùng được nhưng chưa thật sự hài lòng, cần cải thiện thêm về hoàn thiện.",
        "Hàng đúng mẫu nhưng chất lượng chưa như mình mong đợi, hơi tiếc một chút.",
    ],
    1: [
        "Trải nghiệm chưa tốt, sản phẩm không đạt kỳ vọng của mình. Mong shop kiểm tra kỹ hơn.",
        "Mình khá thất vọng vì chất lượng thực tế chưa ổn so với mô tả.",
    ],
}

BOOK_REVIEWS = {
    5: [
        "Sách rất bổ ích, nội dung dễ theo dõi và có nhiều ý áp dụng được ngay.",
        "Giấy in rõ, sách mới đẹp. Nội dung phù hợp để đọc lâu dài và ghi chú.",
        "Một cuốn sách đáng tiền, đọc xong thấy có thêm nhiều góc nhìn thực tế.",
    ],
    4: [
        "Nội dung ổn, trình bày dễ đọc. Một vài phần hơi dày nhưng vẫn đáng mua.",
        "Sách đóng gói tốt, nội dung phù hợp với người muốn tìm hiểu nghiêm túc.",
        "Mình đọc được vài chương thấy khá cuốn, chất lượng sách ổn trong tầm giá.",
    ],
    3: [
        "Sách đọc được, nhưng một số phần hơi khô và cần thời gian để nghiền ngẫm.",
        "Nội dung không tệ, tuy nhiên chưa phù hợp lắm với kỳ vọng ban đầu của mình.",
    ],
    2: [
        "Sách hơi khó đọc với người mới, phần trình bày chưa thật sự dễ tiếp cận.",
        "Nội dung có ích nhưng không cuốn lắm, mình chỉ đánh giá ở mức tạm.",
    ],
    1: [
        "Sách không hợp gu đọc của mình, nội dung chưa đem lại giá trị như mong đợi.",
    ],
}

ELECTRONIC_REVIEWS = {
    5: [
        "Máy chạy mượt, ngoại hình đẹp và đúng cấu hình. Mình dùng vài ngày thấy rất ổn.",
        "Sản phẩm chính hãng, hiệu năng tốt, đóng gói chắc chắn. Rất hài lòng.",
        "Dùng cho học tập và làm việc đều ổn, pin và màn hình đáp ứng tốt nhu cầu.",
    ],
    4: [
        "Thiết bị hoạt động ổn, tốc độ tốt. Hộp hơi móp nhẹ nhưng sản phẩm không vấn đề gì.",
        "Hiệu năng đúng kỳ vọng, giá hợp lý. Cần thêm thời gian dùng lâu dài để đánh giá kỹ hơn.",
        "Sản phẩm đẹp, setup nhanh. Phụ kiện đi kèm ở mức vừa đủ.",
    ],
    3: [
        "Dùng cơ bản ổn, nhưng chưa quá ấn tượng về pin và độ hoàn thiện.",
        "Sản phẩm đúng mô tả, tuy nhiên giao hàng hơi lâu hơn dự kiến.",
    ],
    2: [
        "Thiết bị dùng được nhưng nóng hơn mình nghĩ, cần theo dõi thêm.",
        "Trải nghiệm chưa thật sự mượt, hy vọng shop hỗ trợ tốt nếu có vấn đề.",
    ],
    1: [
        "Mình chưa hài lòng vì sản phẩm hoạt động không ổn định như mong đợi.",
    ],
}

FASHION_REVIEWS = {
    5: [
        "Chất vải/form dáng đẹp, mặc lên rất vừa. Màu bên ngoài giống hình.",
        "Sản phẩm đẹp hơn mong đợi, đường may ổn và cảm giác dùng rất thoải mái.",
        "Mình rất thích mẫu này, dễ phối đồ và chất lượng tốt trong tầm giá.",
    ],
    4: [
        "Form khá đẹp, chất liệu ổn. Size hơi rộng nhẹ nhưng vẫn mặc được.",
        "Màu sắc và kiểu dáng đúng hình, giao hàng nhanh. Nhìn chung đáng mua.",
        "Sản phẩm ổn, đóng gói sạch sẽ. Nếu chất liệu dày hơn chút nữa thì hoàn hảo.",
    ],
    3: [
        "Mẫu mã đẹp nhưng chất liệu chỉ ở mức tạm, phù hợp giá tiền.",
        "Sản phẩm dùng được, tuy nhiên size hơi khác so với mình tưởng tượng.",
    ],
    2: [
        "Form chưa thật sự hợp với mình, chất liệu bình thường.",
        "Sản phẩm đúng mẫu nhưng đường may chưa đều ở vài chỗ.",
    ],
    1: [
        "Mình không ưng form dáng thực tế, mặc lên không giống kỳ vọng.",
    ],
}


def fetch_products():
    response = requests.get(f"{PRODUCT_SERVICE_URL}/api/products/", timeout=20)
    response.raise_for_status()
    data = response.json()
    return data.get("results", data) if isinstance(data, dict) else data


def ratings_for(index):
    patterns = [
        [5, 4, 5],
        [4, 5, 4],
        [5, 4, 3],
        [4, 3, 5],
        [5, 5, 4],
        [3, 4, 4],
    ]
    ratings = list(patterns[index % len(patterns)])
    if index % 19 == 0:
        ratings[1] = 2
    if index % 43 == 0:
        ratings[2] = 1
    return ratings


def templates_for(product_type):
    if product_type == "book":
        return BOOK_REVIEWS
    if product_type == "electronic":
        return ELECTRONIC_REVIEWS
    if product_type == "fashion":
        return FASHION_REVIEWS
    return GENERAL_REVIEWS


def review_text(product, rating, slot):
    product_type = str(product.get("discriminator") or product.get("product_type") or "").lower()
    templates = templates_for(product_type)
    options = templates.get(rating) or GENERAL_REVIEWS[rating]
    text = options[slot % len(options)]
    name = product.get("name") or "sản phẩm"
    if rating >= 4 and slot == 0:
        return f"{name}: {text}"
    return text


def main():
    products = fetch_products()
    created = 0
    updated = 0

    for index, product in enumerate(products):
        product_id = product.get("id")
        if not product_id:
            continue
        for slot, rating in enumerate(ratings_for(index)):
            user_id = uuid.uuid5(REVIEW_NAMESPACE, f"{product_id}-{slot}")
            username = CUSTOMERS[(index + slot) % len(CUSTOMERS)]
            content = review_text(product, rating, slot)

            comment = Comment.objects.filter(
                product_id=product_id,
                user_id=user_id,
                parent__isnull=True,
            ).first()
            if comment:
                comment.username = username
                comment.role = "customer"
                comment.content = content
                comment.rating = rating
                comment.save()
                updated += 1
            else:
                Comment.objects.create(
                    product_id=product_id,
                    user_id=user_id,
                    username=username,
                    role="customer",
                    content=content,
                    rating=rating,
                    parent=None,
                )
                created += 1

    print(f"[seed-reviews] products={len(products)} created={created} updated={updated}")
    print(f"[seed-reviews] total_reviews={Comment.objects.filter(parent__isnull=True, rating__isnull=False).count()}")


main()
