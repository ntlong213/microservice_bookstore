-- ============================================================
-- shipping_db - Shipping Service (aligned with Django models)
-- ============================================================
CREATE DATABASE IF NOT EXISTS shipping_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE shipping_db;

CREATE TABLE IF NOT EXISTS carriers (
    id             CHAR(36)     NOT NULL PRIMARY KEY,
    name           VARCHAR(100) NOT NULL,
    code           VARCHAR(50)  NOT NULL UNIQUE,
    contact_number VARCHAR(20)      NULL,
    is_active      TINYINT(1)   NOT NULL DEFAULT 1
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS shipments (
    id                       CHAR(36)      NOT NULL PRIMARY KEY,
    order_id                 CHAR(36)      NOT NULL,
    user_id                  CHAR(36)      NOT NULL,
    address_id               CHAR(36)          NULL,
    carrier_id               CHAR(36)          NULL,
    carrier_shipment_id      VARCHAR(100)      NULL,
    method                   VARCHAR(20)   NOT NULL DEFAULT 'STANDARD',
    status                   VARCHAR(20)   NOT NULL DEFAULT 'PREPARING',
    shipping_address_snapshot JSON         NOT NULL,
    weight                   DOUBLE        NOT NULL DEFAULT 0,
    length                   DOUBLE        NOT NULL DEFAULT 0,
    width                    DOUBLE        NOT NULL DEFAULT 0,
    height                   DOUBLE        NOT NULL DEFAULT 0,
    shipping_fee             DECIMAL(12,2) NOT NULL DEFAULT 0,
    tracking_number          VARCHAR(100)      NULL,
    estimated_delivery_at    DATETIME          NULL,
    shipped_at               DATETIME          NULL,
    delivered_at             DATETIME          NULL,
    created_at               DATETIME      NOT NULL,
    updated_at               DATETIME      NOT NULL,
    UNIQUE KEY uq_shipments_tracking_number (tracking_number),
    KEY idx_shipments_order (order_id),
    KEY idx_shipments_user (user_id),
    KEY idx_shipments_address (address_id),
    KEY idx_shipments_status (status),
    CONSTRAINT fk_shipments_carrier
        FOREIGN KEY (carrier_id) REFERENCES carriers(id)
        ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS shipment_logs (
    id          CHAR(36)     NOT NULL PRIMARY KEY,
    shipment_id CHAR(36)     NOT NULL,
    status      VARCHAR(50)  NOT NULL,
    location    VARCHAR(255)     NULL,
    description LONGTEXT         NULL,
    created_at  VARCHAR(255)     NULL,
    CONSTRAINT fk_shipment_logs_shipment
        FOREIGN KEY (shipment_id) REFERENCES shipments(id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
