-- ================================================
--  ecom-final — Database Initialization
--  Mỗi microservice có database riêng (Database per Service pattern)
-- ================================================

-- User Service: quản lý người dùng, xác thực, phân quyền
CREATE DATABASE IF NOT EXISTS user_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- Product Service: sản phẩm (Book, Electronics, Fashion) + danh mục
CREATE DATABASE IF NOT EXISTS product_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- Cart Service: giỏ hàng của người dùng
CREATE DATABASE IF NOT EXISTS cart_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- Order Service: đơn hàng
CREATE DATABASE IF NOT EXISTS order_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- Payment Service: thanh toán (pending / success / failed)
CREATE DATABASE IF NOT EXISTS payment_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- Shipping Service: giao hàng (processing / shipping / delivered)
CREATE DATABASE IF NOT EXISTS shipping_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- API Gateway: session, migrations
CREATE DATABASE IF NOT EXISTS gateway_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- Comment & Rate Service: đánh giá và bình luận sản phẩm
CREATE DATABASE IF NOT EXISTS comment_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- Cấp quyền
GRANT ALL PRIVILEGES ON *.* TO 'root'@'%' WITH GRANT OPTION;
FLUSH PRIVILEGES;
