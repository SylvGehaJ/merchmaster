-- ============================================================================
--  АС «МерчМастер» — схема базы данных PostgreSQL
--  Курсовая работа: разработка автоматизированной системы
--
--  Скрипт создаёт 7 таблиц, ограничения целостности и индексы.
--  Запуск: psql -U postgres -d merchmaster -f schema.sql
--  либо:   python setup_db.py --reset --demo
-- ============================================================================

-- ---------------------------------------------------------------------------
-- 1. Справочник ролей
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS roles (
    id   SERIAL PRIMARY KEY,
    code VARCHAR(30)  UNIQUE NOT NULL,
    name VARCHAR(100) NOT NULL
);

COMMENT ON TABLE  roles      IS 'Справочник ролей пользователей';
COMMENT ON COLUMN roles.code IS 'Код роли: admin, manager, cashier, accountant';

-- ---------------------------------------------------------------------------
-- 2. Справочник категорий товаров
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS categories (
    id   SERIAL PRIMARY KEY,
    name VARCHAR(100) UNIQUE NOT NULL
);

COMMENT ON TABLE categories IS 'Справочник категорий товаров';

-- ---------------------------------------------------------------------------
-- 3. Пользователи
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    id            SERIAL PRIMARY KEY,
    username      VARCHAR(50)  UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    salt          VARCHAR(64)  NOT NULL,
    full_name     VARCHAR(150) NOT NULL,
    role_id       INTEGER      NOT NULL REFERENCES roles(id) ON DELETE RESTRICT,
    is_active     BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at    TIMESTAMP    NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE  users               IS 'Пользователи системы';
COMMENT ON COLUMN users.password_hash IS 'PBKDF2-HMAC-SHA256, 150 000 итераций';
COMMENT ON COLUMN users.salt          IS 'Индивидуальная соль пользователя';
COMMENT ON COLUMN users.is_active     IS 'Мягкое удаление: история операций сохраняется';

-- ---------------------------------------------------------------------------
-- 4. Товары
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS products (
    id             SERIAL PRIMARY KEY,
    article        VARCHAR(50)  UNIQUE NOT NULL,
    name           VARCHAR(200) NOT NULL,
    category_id    INTEGER      REFERENCES categories(id) ON DELETE RESTRICT,
    size           VARCHAR(20),
    stock          INTEGER      NOT NULL DEFAULT 0 CHECK (stock >= 0),
    price          NUMERIC(10, 2) NOT NULL DEFAULT 0 CHECK (price >= 0),
    purchase_price NUMERIC(10, 2) NOT NULL DEFAULT 0 CHECK (purchase_price >= 0),
    created_at     TIMESTAMP    NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE  products       IS 'Номенклатура магазина и остатки';
COMMENT ON COLUMN products.stock IS 'Текущий остаток; отрицательным быть не может';

-- ---------------------------------------------------------------------------
-- 5. Продажи
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS sales (
    id            SERIAL PRIMARY KEY,
    date          TIMESTAMP      NOT NULL DEFAULT NOW(),
    product_id    INTEGER        NOT NULL REFERENCES products(id) ON DELETE RESTRICT,
    quantity      INTEGER        NOT NULL CHECK (quantity > 0),
    price_at_sale NUMERIC(10, 2) NOT NULL CHECK (price_at_sale >= 0),
    total         NUMERIC(10, 2) NOT NULL CHECK (total >= 0),
    user_id       INTEGER        NOT NULL REFERENCES users(id) ON DELETE RESTRICT
);

COMMENT ON TABLE  sales               IS 'История продаж';
COMMENT ON COLUMN sales.price_at_sale IS 'Цена на момент продажи: старые чек-суммы не меняются';

-- ---------------------------------------------------------------------------
-- 6. Поступления
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS arrivals (
    id             SERIAL PRIMARY KEY,
    date           TIMESTAMP      NOT NULL DEFAULT NOW(),
    product_id     INTEGER        NOT NULL REFERENCES products(id) ON DELETE RESTRICT,
    quantity       INTEGER        NOT NULL CHECK (quantity > 0),
    purchase_price NUMERIC(10, 2) NOT NULL CHECK (purchase_price >= 0),
    total          NUMERIC(10, 2) NOT NULL CHECK (total >= 0),
    user_id        INTEGER        NOT NULL REFERENCES users(id) ON DELETE RESTRICT
);

COMMENT ON TABLE arrivals IS 'История поступлений товара от поставщиков';

-- ---------------------------------------------------------------------------
-- 7. Дополнительные расходы
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS expenses (
    id      SERIAL PRIMARY KEY,
    date    TIMESTAMP      NOT NULL DEFAULT NOW(),
    name    VARCHAR(200)   NOT NULL,
    amount  NUMERIC(10, 2) NOT NULL CHECK (amount > 0),
    user_id INTEGER        NOT NULL REFERENCES users(id) ON DELETE RESTRICT
);

COMMENT ON TABLE expenses IS 'Аренда, зарплата, реклама и прочие расходы';

-- ---------------------------------------------------------------------------
-- Индексы для часто используемых запросов
-- ---------------------------------------------------------------------------
CREATE INDEX IF NOT EXISTS idx_products_name_lower ON products (LOWER(name));
CREATE INDEX IF NOT EXISTS idx_products_category   ON products (category_id);
CREATE INDEX IF NOT EXISTS idx_sales_date          ON sales (date);
CREATE INDEX IF NOT EXISTS idx_sales_product       ON sales (product_id);
CREATE INDEX IF NOT EXISTS idx_sales_user          ON sales (user_id);
CREATE INDEX IF NOT EXISTS idx_arrivals_date       ON arrivals (date);
CREATE INDEX IF NOT EXISTS idx_arrivals_product    ON arrivals (product_id);
CREATE INDEX IF NOT EXISTS idx_expenses_date       ON expenses (date);

-- ---------------------------------------------------------------------------
-- Справочные данные
-- ---------------------------------------------------------------------------
INSERT INTO roles (code, name) VALUES
    ('admin',      'Администратор'),
    ('manager',    'Менеджер'),
    ('cashier',    'Кассир'),
    ('accountant', 'Бухгалтер')
ON CONFLICT (code) DO UPDATE SET name = EXCLUDED.name;

INSERT INTO categories (name) VALUES
    ('Одежда'),
    ('Обувь'),
    ('Аксессуары'),
    ('Головные уборы'),
    ('Спорт'),
    ('Другое')
ON CONFLICT (name) DO NOTHING;
