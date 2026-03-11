-- Enums
CREATE TYPE plan_type AS ENUM ('free', 'pro', 'enterprise');
CREATE TYPE user_role AS ENUM ('owner', 'admin', 'viewer');
CREATE TYPE channel_name AS ENUM ('shopify', 'amazon', 'ebay');
CREATE TYPE channel_status AS ENUM ('connected', 'disconnected');
CREATE TYPE decided_by AS ENUM ('agent', 'human');
CREATE TYPE agent_type AS ENUM ('pricing', 'inventory', 'analytics', 'safety');
CREATE TYPE risk_level AS ENUM ('low', 'medium', 'high');
CREATE TYPE action_status AS ENUM ('proposed', 'approved', 'executed', 'rejected');
CREATE TYPE autonomy_level AS ENUM ('low', 'medium', 'high');
CREATE TYPE alert_type AS ENUM ('price', 'inventory', 'anomaly', 'system');
CREATE TYPE alert_severity AS ENUM ('info', 'warning', 'critical');
CREATE TYPE integration_provider AS ENUM ('shopify', 'amazon', 'stripe');
CREATE TYPE integration_status AS ENUM ('active', 'inactive', 'error');

-- Tables
CREATE TABLE merchants (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    plan plan_type NOT NULL DEFAULT 'free',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_merchants_email ON merchants (email);

CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    merchant_id INTEGER NOT NULL REFERENCES merchants(id) ON DELETE CASCADE,
    email VARCHAR(255) NOT NULL UNIQUE,
    hashed_password VARCHAR(255) NOT NULL,
    name VARCHAR(255) NOT NULL,
    role user_role NOT NULL DEFAULT 'viewer',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_users_email ON users (email);
CREATE INDEX ix_users_merchant_id ON users (merchant_id);

CREATE TABLE products (
    id SERIAL PRIMARY KEY,
    merchant_id INTEGER NOT NULL REFERENCES merchants(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    sku VARCHAR(100) NOT NULL,
    description TEXT,
    base_cost FLOAT NOT NULL,
    current_price FLOAT NOT NULL,
    category VARCHAR(100) NOT NULL DEFAULT 'general',
    image_url VARCHAR(500),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_products_merchant_id ON products (merchant_id);
CREATE INDEX ix_products_sku ON products (sku);

CREATE TABLE channels (
    id SERIAL PRIMARY KEY,
    merchant_id INTEGER NOT NULL REFERENCES merchants(id) ON DELETE CASCADE,
    name channel_name NOT NULL,
    status channel_status NOT NULL DEFAULT 'connected',
    config_json TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_channels_merchant_id ON channels (merchant_id);

CREATE TABLE price_history (
    id SERIAL PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    channel_id INTEGER NOT NULL REFERENCES channels(id) ON DELETE CASCADE,
    old_price FLOAT NOT NULL,
    new_price FLOAT NOT NULL,
    reason VARCHAR(500) NOT NULL,
    decided_by decided_by NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_price_history_product_id ON price_history (product_id);
CREATE INDEX ix_price_history_channel_id ON price_history (channel_id);

CREATE TABLE inventory (
    id SERIAL PRIMARY KEY,
    product_id INTEGER NOT NULL REFERENCES products(id) ON DELETE CASCADE,
    channel_id INTEGER NOT NULL REFERENCES channels(id) ON DELETE CASCADE,
    quantity INTEGER NOT NULL DEFAULT 0,
    reserved INTEGER NOT NULL DEFAULT 0,
    reorder_point INTEGER NOT NULL DEFAULT 10,
    last_synced TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_inventory_product_id ON inventory (product_id);
CREATE INDEX ix_inventory_channel_id ON inventory (channel_id);

CREATE TABLE agent_actions (
    id SERIAL PRIMARY KEY,
    merchant_id INTEGER NOT NULL REFERENCES merchants(id) ON DELETE CASCADE,
    agent_type agent_type NOT NULL,
    action_type VARCHAR(100) NOT NULL,
    description VARCHAR(1000) NOT NULL,
    risk_level risk_level NOT NULL,
    status action_status NOT NULL DEFAULT 'proposed',
    metadata_json TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_agent_actions_merchant_id ON agent_actions (merchant_id);
CREATE INDEX ix_agent_actions_agent_type ON agent_actions (agent_type);

CREATE TABLE agent_configs (
    id SERIAL PRIMARY KEY,
    merchant_id INTEGER NOT NULL REFERENCES merchants(id) ON DELETE CASCADE,
    agent_type agent_type NOT NULL,
    enabled BOOLEAN NOT NULL DEFAULT true,
    autonomy_level autonomy_level NOT NULL DEFAULT 'low',
    max_price_change_pct FLOAT NOT NULL DEFAULT 5.0,
    max_daily_actions INTEGER NOT NULL DEFAULT 50,
    config_json TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_agent_configs_merchant_id ON agent_configs (merchant_id);

CREATE TABLE alerts (
    id SERIAL PRIMARY KEY,
    merchant_id INTEGER NOT NULL REFERENCES merchants(id) ON DELETE CASCADE,
    type alert_type NOT NULL,
    severity alert_severity NOT NULL,
    title VARCHAR(255) NOT NULL,
    message TEXT NOT NULL,
    acknowledged BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_alerts_merchant_id ON alerts (merchant_id);

CREATE TABLE integrations (
    id SERIAL PRIMARY KEY,
    merchant_id INTEGER NOT NULL REFERENCES merchants(id) ON DELETE CASCADE,
    provider integration_provider NOT NULL,
    status integration_status NOT NULL DEFAULT 'inactive',
    last_sync TIMESTAMPTZ,
    config_json TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_integrations_merchant_id ON integrations (merchant_id);

CREATE TYPE order_status AS ENUM ('pending', 'confirmed', 'shipped', 'delivered', 'cancelled', 'refunded');

CREATE TABLE orders (
    id SERIAL PRIMARY KEY,
    merchant_id INTEGER NOT NULL REFERENCES merchants(id) ON DELETE CASCADE,
    channel_id INTEGER REFERENCES channels(id) ON DELETE SET NULL,
    product_id INTEGER REFERENCES products(id) ON DELETE SET NULL,
    external_order_id VARCHAR(255),
    quantity INTEGER NOT NULL DEFAULT 1,
    unit_price FLOAT NOT NULL,
    total FLOAT NOT NULL,
    status order_status NOT NULL DEFAULT 'confirmed',
    currency VARCHAR(3) NOT NULL DEFAULT 'USD',
    customer_email VARCHAR(255),
    order_date TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_orders_merchant_id ON orders (merchant_id);
CREATE INDEX ix_orders_channel_id ON orders (channel_id);
CREATE INDEX ix_orders_product_id ON orders (product_id);
CREATE INDEX ix_orders_external_order_id ON orders (external_order_id);
CREATE INDEX ix_orders_order_date ON orders (order_date);

-- Alembic version tracking
CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL PRIMARY KEY
);
INSERT INTO alembic_version VALUES ('001_initial');
