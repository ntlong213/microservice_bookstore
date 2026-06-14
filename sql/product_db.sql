-- ============================================================
-- product_db - Product Service (aligned with Django models)
-- ============================================================
CREATE DATABASE IF NOT EXISTS product_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE product_db;

CREATE TABLE IF NOT EXISTS categories (
    id          CHAR(36)     NOT NULL PRIMARY KEY,
    name        VARCHAR(255) NOT NULL,
    slug        VARCHAR(300) NOT NULL UNIQUE,
    description LONGTEXT         NULL,
    parent_id   CHAR(36)         NULL,
    CONSTRAINT fk_categories_parent
        FOREIGN KEY (parent_id) REFERENCES categories(id)
        ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS brands (
    id          CHAR(36)     NOT NULL PRIMARY KEY,
    name        VARCHAR(255) NOT NULL UNIQUE,
    logo_url    VARCHAR(500)     NULL,
    description LONGTEXT         NULL,
    country     VARCHAR(100)     NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS authors (
    id    CHAR(36)     NOT NULL PRIMARY KEY,
    name  VARCHAR(255) NOT NULL,
    bio   LONGTEXT         NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS publishers (
    id      CHAR(36)     NOT NULL PRIMARY KEY,
    name    VARCHAR(255) NOT NULL,
    address LONGTEXT         NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS products (
    id             CHAR(36)      NOT NULL PRIMARY KEY,
    name           VARCHAR(255)      NULL,
    slug           VARCHAR(300)      NULL UNIQUE,
    category_id    CHAR(36)          NULL,
    origin         VARCHAR(50)       NULL,
    price          DECIMAL(15,2) NOT NULL DEFAULT 0,
    original_price DECIMAL(15,2)     NULL,
    import_price   DECIMAL(15,2) NOT NULL DEFAULT 0,
    stock          INT           NOT NULL DEFAULT 0,
    sold_count     INT           NOT NULL DEFAULT 0,
    rating         INT               NULL DEFAULT 0,
    avg_rating     DOUBLE        NOT NULL DEFAULT 0,
    review_count   INT           NOT NULL DEFAULT 0,
    image_url      VARCHAR(1000)     NULL,
    tags           VARCHAR(500)  NOT NULL DEFAULT '',
    is_active      TINYINT(1)    NOT NULL DEFAULT 1,
    is_featured    TINYINT(1)    NOT NULL DEFAULT 0,
    status         VARCHAR(20)   NOT NULL DEFAULT 'NEW',
    created_at     DATETIME          NULL,
    updated_at     DATETIME          NULL,
    view_count     BIGINT        NOT NULL DEFAULT 0,
    description    LONGTEXT          NULL,
    color          VARCHAR(50)       NULL,
    brand_id       CHAR(36)          NULL,
    discriminator  VARCHAR(255)      NULL,
    CONSTRAINT fk_products_category
        FOREIGN KEY (category_id) REFERENCES categories(id)
        ON DELETE SET NULL,
    CONSTRAINT fk_products_brand
        FOREIGN KEY (brand_id) REFERENCES brands(id)
        ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS books (
    product_ptr_id CHAR(36)  NOT NULL PRIMARY KEY,
    author_id      CHAR(36)      NULL,
    publisher_id   CHAR(36)      NULL,
    isbn           VARCHAR(20) NOT NULL DEFAULT '',
    pub_date       VARCHAR(50)     NULL,
    publish_year   INT             NULL,
    language       VARCHAR(50)     NULL,
    pages          INT             NULL,
    page_count     INT             NULL,
    format         VARCHAR(50)     NULL,
    CONSTRAINT fk_books_product
        FOREIGN KEY (product_ptr_id) REFERENCES products(id)
        ON DELETE CASCADE,
    CONSTRAINT fk_books_author
        FOREIGN KEY (author_id) REFERENCES authors(id)
        ON DELETE SET NULL,
    CONSTRAINT fk_books_publisher
        FOREIGN KEY (publisher_id) REFERENCES publishers(id)
        ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS fashion_products (
    product_ptr_id CHAR(36)  NOT NULL PRIMARY KEY,
    sizes          VARCHAR(200) NOT NULL DEFAULT '',
    colors         VARCHAR(200) NOT NULL DEFAULT '',
    size           VARCHAR(20)      NULL,
    material       VARCHAR(100)     NULL,
    gender         VARCHAR(20)      NULL,
    season         VARCHAR(50)      NULL,
    CONSTRAINT fk_fashion_product
        FOREIGN KEY (product_ptr_id) REFERENCES products(id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS electronic_products (
    product_ptr_id CHAR(36)  NOT NULL PRIMARY KEY,
    model          VARCHAR(100)     NULL,
    model_number   VARCHAR(100) NOT NULL DEFAULT '',
    tech_spec      JSON            NULL,
    specs          LONGTEXT     NOT NULL DEFAULT '',
    warranty_period DATE           NULL,
    `condition`    VARCHAR(50)      NULL,
    voltage        DOUBLE           NULL,
    CONSTRAINT fk_electronic_product
        FOREIGN KEY (product_ptr_id) REFERENCES products(id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS product_images (
    id         CHAR(36)     NOT NULL PRIMARY KEY,
    product_id CHAR(36)     NOT NULL,
    img_url    VARCHAR(500) NOT NULL,
    public_id  VARCHAR(255)     NULL,
    is_avatar  TINYINT(1)   NOT NULL DEFAULT 0,
    created_at DATETIME     NOT NULL,
    CONSTRAINT fk_product_images_product
        FOREIGN KEY (product_id) REFERENCES products(id)
        ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS stock_reservations (
    id         CHAR(36)  NOT NULL PRIMARY KEY,
    product_id CHAR(36)  NOT NULL,
    order_id   CHAR(36)  NOT NULL,
    quantity   INT       NOT NULL,
    status     VARCHAR(50)   NULL,
    expires_at DATETIME  NOT NULL,
    created_at VARCHAR(255)  NULL,
    updated_at DATETIME      NULL,
    CONSTRAINT fk_stock_reservations_product
        FOREIGN KEY (product_id) REFERENCES products(id)
        ON DELETE CASCADE,
    KEY idx_stock_reservations_product_status (product_id, status),
    KEY idx_stock_reservations_order_id (order_id),
    KEY idx_stock_reservations_expires_at (expires_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
