-- ============================================================
-- cart_db - Cart Service (aligned with Django models)
-- ============================================================
CREATE DATABASE IF NOT EXISTS cart_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE cart_db;

CREATE TABLE IF NOT EXISTS carts (
    id         CHAR(36)  NOT NULL PRIMARY KEY,
    user_id    CHAR(36)  NOT NULL,
    created_at DATETIME  NOT NULL,
    updated_at DATETIME  NOT NULL,
    UNIQUE KEY uq_carts_user (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS cart_items (
    id          CHAR(36)     NOT NULL PRIMARY KEY,
    cart_id     CHAR(36)     NOT NULL,
    product_id  CHAR(36)     NOT NULL,
    sales_price DECIMAL(12,2) NOT NULL,
    quantity    INT          NOT NULL DEFAULT 1,
    CONSTRAINT fk_cart_items_cart
        FOREIGN KEY (cart_id) REFERENCES carts(id)
        ON DELETE CASCADE,
    UNIQUE KEY uq_cart_items_cart_product (cart_id, product_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
