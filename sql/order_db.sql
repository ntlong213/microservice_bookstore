-- ============================================================
-- order_db - Order Service (aligned with Django models)
-- ============================================================
CREATE DATABASE IF NOT EXISTS order_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE order_db;

CREATE TABLE IF NOT EXISTS orders (
    id                CHAR(36)      NOT NULL PRIMARY KEY,
    user_id           CHAR(36)      NOT NULL,
    total_price       DECIMAL(15,2) NOT NULL,
    shipping_fee      DECIMAL(12,2) NOT NULL DEFAULT 0,
    status            VARCHAR(20)   NOT NULL DEFAULT 'PENDING',
    shipping_method   VARCHAR(30)   NOT NULL DEFAULT 'STANDARD',
    tracking_number   VARCHAR(100)      NULL,
    shipping_address  JSON          NOT NULL,
    note              LONGTEXT          NULL,
    created_at        DATETIME      NOT NULL,
    updated_at        DATETIME      NOT NULL,
    confirmed_by      CHAR(36)          NULL,
    confirmed_at      DATETIME          NULL,
    is_paid           TINYINT(1)    NOT NULL DEFAULT 0,
    UNIQUE KEY uq_orders_tracking_number (tracking_number)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS order_items (
    id          CHAR(36)      NOT NULL PRIMARY KEY,
    order_id    CHAR(36)      NOT NULL,
    product_id  CHAR(36)      NOT NULL,
    quantity    INT           NOT NULL DEFAULT 1,
    sales_price DECIMAL(12,2) NOT NULL,
    CONSTRAINT fk_order_items_order
        FOREIGN KEY (order_id) REFERENCES orders(id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS order_timeline (
    id              CHAR(36)    NOT NULL PRIMARY KEY,
    order_id        CHAR(36)    NOT NULL,
    previous_status VARCHAR(20) NOT NULL,
    current_status  VARCHAR(20) NOT NULL,
    changed_by      CHAR(36)    NOT NULL,
    note            LONGTEXT        NULL,
    created_at      DATETIME    NOT NULL,
    CONSTRAINT fk_order_timeline_order
        FOREIGN KEY (order_id) REFERENCES orders(id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS order_payments (
    id             CHAR(36)      NOT NULL PRIMARY KEY,
    order_id       CHAR(36)      NOT NULL,
    payment_method VARCHAR(30)   NOT NULL,
    status         VARCHAR(20)   NOT NULL DEFAULT 'PENDING',
    transaction_id VARCHAR(255)      NULL,
    gateway_response JSON            NULL,
    amount         DECIMAL(15,2) NOT NULL,
    paid_at         DATETIME          NULL,
    created_at      DATETIME      NOT NULL,
    CONSTRAINT fk_order_payments_order
        FOREIGN KEY (order_id) REFERENCES orders(id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
