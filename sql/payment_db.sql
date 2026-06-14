-- ============================================================
-- payment_db - Payment Service (aligned with Django models)
-- ============================================================
CREATE DATABASE IF NOT EXISTS payment_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE payment_db;

CREATE TABLE IF NOT EXISTS payments (
    id                     CHAR(36)      NOT NULL PRIMARY KEY,
    order_id               CHAR(36)      NOT NULL,
    user_id                CHAR(36)      NOT NULL,
    amount                 DECIMAL(15,2) NOT NULL,
    currency               VARCHAR(10)   NOT NULL DEFAULT 'VND',
    method                 VARCHAR(30)   NOT NULL DEFAULT 'COD',
    status                 VARCHAR(20)   NOT NULL DEFAULT 'PENDING',
    reference_number       VARCHAR(100)  NOT NULL,
    external_transaction_id VARCHAR(100)     NULL,
    paid_at                DATETIME          NULL,
    created_at             DATETIME      NOT NULL,
    updated_at             DATETIME      NOT NULL,
    UNIQUE KEY uq_payments_reference (reference_number),
    KEY idx_payments_order (order_id),
    KEY idx_payments_user (user_id),
    KEY idx_payments_external_tx (external_transaction_id),
    KEY idx_payments_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
