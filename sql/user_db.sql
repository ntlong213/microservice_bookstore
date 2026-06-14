-- ============================================================
-- user_db - User Service (aligned with Django models)
-- ============================================================
CREATE DATABASE IF NOT EXISTS user_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE user_db;

-- Base user table (AbstractUser + custom fields)
CREATE TABLE IF NOT EXISTS users_user (
    id              CHAR(36)      NOT NULL PRIMARY KEY,
    password        VARCHAR(128)  NOT NULL,
    last_login      DATETIME          NULL,
    is_superuser    TINYINT(1)    NOT NULL DEFAULT 0,
    username        VARCHAR(150)  NOT NULL UNIQUE,
    first_name      VARCHAR(150)  NOT NULL DEFAULT '',
    last_name       VARCHAR(150)  NOT NULL DEFAULT '',
    email           VARCHAR(254)  NOT NULL DEFAULT '',
    is_staff        TINYINT(1)    NOT NULL DEFAULT 0,
    is_active       TINYINT(1)    NOT NULL DEFAULT 1,
    date_joined     DATETIME      NOT NULL,
    phone_number    VARCHAR(10)   NOT NULL,
    date_of_birth   DATE              NULL,
    gender          VARCHAR(10)       NULL,
    avatar_url      VARCHAR(500)      NULL,
    role            VARCHAR(20)   NOT NULL DEFAULT 'customer',
    `column`        VARCHAR(255)      NULL,
    discriminator   VARCHAR(255)      NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS users_admin (
    user_ptr_id  CHAR(36)     NOT NULL PRIMARY KEY,
    position     VARCHAR(100) NOT NULL,
    CONSTRAINT fk_users_admin_user
        FOREIGN KEY (user_ptr_id) REFERENCES users_user(id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS users_staff (
    user_ptr_id       CHAR(36)     NOT NULL PRIMARY KEY,
    employment_type   VARCHAR(100) NOT NULL,
    CONSTRAINT fk_users_staff_user
        FOREIGN KEY (user_ptr_id) REFERENCES users_user(id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS users_customer (
    user_ptr_id  CHAR(36) NOT NULL PRIMARY KEY,
    height       DOUBLE       NULL,
    weight       DOUBLE       NULL,
    foot_length  DOUBLE       NULL,
    CONSTRAINT fk_users_customer_user
        FOREIGN KEY (user_ptr_id) REFERENCES users_user(id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS users_address (
    id        CHAR(36)     NOT NULL PRIMARY KEY,
    address   VARCHAR(500) NOT NULL,
    user_id   CHAR(36)     NOT NULL,
    CONSTRAINT fk_users_address_user
        FOREIGN KEY (user_id) REFERENCES users_user(id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS users_favoriteproduct (
    id          CHAR(36)     NOT NULL PRIMARY KEY,
    customer_id CHAR(36)     NOT NULL,
    product_id  CHAR(36)     NOT NULL,
    name        VARCHAR(255)     NULL,
    origin      VARCHAR(255)     NULL,
    price       DECIMAL(10,2)    NULL,
    stock       INT             NULL,
    status      VARCHAR(20)  NOT NULL DEFAULT 'NEW',
    created_at  DATETIME     NOT NULL,
    CONSTRAINT fk_users_favoriteproduct_customer
        FOREIGN KEY (customer_id) REFERENCES users_user(id)
        ON DELETE CASCADE,
    UNIQUE KEY uq_users_favorite_customer_product (customer_id, product_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
