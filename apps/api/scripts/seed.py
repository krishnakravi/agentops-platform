"""Database seeding script with realistic e-commerce data."""

import asyncio
import json
import random
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

# Add the api directory to the path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


from app.database import async_session_factory, engine
from app.models import Base
from app.models.agent_action import ActionStatus, AgentAction, AgentType, RiskLevel
from app.models.agent_config import AgentConfig, AutonomyLevel
from app.models.alert import Alert, AlertSeverity, AlertType
from app.models.channel import Channel, ChannelName, ChannelStatus
from app.models.integration import Integration, IntegrationProvider, IntegrationStatus
from app.models.inventory import Inventory
from app.models.merchant import Merchant, PlanType
from app.models.order import Order, OrderStatus
from app.models.price_history import DecidedBy, PriceHistory
from app.models.product import Product
from app.models.user import User, UserRole
from app.utils.security import hash_password

random.seed(42)

NOW = datetime.now(UTC)


def random_past(days_back: int = 30) -> datetime:
    delta = timedelta(
        days=random.randint(0, days_back),
        hours=random.randint(0, 23),
        minutes=random.randint(0, 59),
    )
    return NOW - delta


async def seed():
    # Safety: refuse to run in production
    import os
    env = os.environ.get("ENVIRONMENT", "development")
    if env == "production":
        print("ERROR: Seed script cannot run in production (ENVIRONMENT=production). Aborting.")
        sys.exit(1)

    # Create tables (destructive — only for dev/staging)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    async with async_session_factory() as db:
        # --- Merchant ---
        merchant = Merchant(
            name="TechGear Direct",
            email="info@techgear.com",
            plan=PlanType.PRO,
        )
        db.add(merchant)
        await db.flush()

        # --- User ---
        user = User(
            merchant_id=merchant.id,
            email="admin@techgear.com",
            hashed_password=hash_password("password123"),
            name="Alex Chen",
            role=UserRole.OWNER,
        )
        db.add(user)
        await db.flush()

        # --- Channels ---
        channels_data = [
            (
                ChannelName.SHOPIFY,
                ChannelStatus.CONNECTED,
                {
                    "store_url": "techgear-direct.myshopify.com",
                    "api_version": "2025-01",
                },
            ),
            (
                ChannelName.AMAZON,
                ChannelStatus.CONNECTED,
                {"marketplace": "US", "seller_id": "A3BXYZ123"},
            ),
            (
                ChannelName.EBAY,
                ChannelStatus.CONNECTED,
                {
                    "site_id": "EBAY-US",
                    "seller_name": "techgear_direct",
                },
            ),
        ]
        channels = []
        for name, status, config in channels_data:
            ch = Channel(
                merchant_id=merchant.id,
                name=name,
                status=status,
                config_json=json.dumps(config),
            )
            db.add(ch)
            channels.append(ch)
        await db.flush()

        # --- Products ---
        products_data = [
            (
                "Wireless Earbuds Pro", "WEP-001",
                "Premium noise-cancelling wireless earbuds"
                " with 30-hour battery life",
                32.50, 79.99, "audio",
            ),
            (
                "Smart Watch Ultra", "SWU-002",
                "Advanced fitness tracking smartwatch"
                " with AMOLED display",
                125.00, 299.99, "wearables",
            ),
            (
                "USB-C Hub 7-in-1", "UCH-003",
                "Universal USB-C hub with HDMI, USB-A,"
                " SD card, and PD charging",
                18.75, 49.99, "accessories",
            ),
            (
                "Laptop Stand Pro", "LSP-004",
                "Ergonomic aluminum laptop stand"
                " with adjustable height",
                28.00, 89.99, "accessories",
            ),
            (
                "Mechanical Keyboard RGB", "MKR-005",
                "Hot-swappable mechanical keyboard"
                " with per-key RGB lighting",
                55.00, 149.99, "peripherals",
            ),
        ]
        products = []
        for name, sku, desc, cost, price, cat in products_data:
            p = Product(
                merchant_id=merchant.id,
                name=name,
                sku=sku,
                description=desc,
                base_cost=cost,
                current_price=price,
                category=cat,
                image_url=f"https://images.techgear.com/{sku.lower()}.jpg",
            )
            db.add(p)
            products.append(p)
        await db.flush()

        # --- Inventory ---
        inventory_data = [
            # (product_index, channel_index, quantity, reserved, reorder_point)
            (0, 0, 450, 23, 50),   # Earbuds - Shopify
            (0, 1, 680, 45, 100),  # Earbuds - Amazon
            (0, 2, 120, 8, 20),    # Earbuds - eBay
            (1, 0, 200, 12, 30),   # Smart Watch - Shopify
            (1, 1, 350, 28, 50),   # Smart Watch - Amazon
            (1, 2, 75, 5, 15),     # Smart Watch - eBay
            (2, 0, 800, 35, 100),  # USB-C Hub - Shopify
            (2, 1, 1200, 67, 150), # USB-C Hub - Amazon
            (2, 2, 300, 12, 40),   # USB-C Hub - eBay
            (3, 0, 150, 8, 25),    # Laptop Stand - Shopify
            (3, 1, 280, 15, 40),   # Laptop Stand - Amazon
            (3, 2, 60, 3, 10),     # Laptop Stand - eBay
            (4, 0, 320, 18, 40),   # Keyboard - Shopify
            (4, 1, 500, 32, 60),   # Keyboard - Amazon
            (4, 2, 90, 6, 15),     # Keyboard - eBay
        ]
        inventory_items = []
        for pi, ci, qty, res, reorder in inventory_data:
            inv = Inventory(
                product_id=products[pi].id,
                channel_id=channels[ci].id,
                quantity=qty,
                reserved=res,
                reorder_point=reorder,
                last_synced=NOW - timedelta(minutes=random.randint(5, 120)),
            )
            db.add(inv)
            inventory_items.append(inv)
        await db.flush()

        # --- Price History ---
        price_reasons = [
            "Competitor price drop detected",
            "Demand surge - dynamic pricing adjustment",
            "Seasonal promotion pricing",
            "Cost optimization - supplier discount",
            "A/B test result - optimal price point",
            "Market analysis - margin improvement",
            "Inventory clearance pricing",
            "New product launch pricing",
            "Holiday sale adjustment",
            "Bundle pricing optimization",
        ]

        for product in products:
            base = product.current_price
            for _ in range(random.randint(5, 12)):
                channel = random.choice(channels)
                old_price = round(base * random.uniform(0.85, 1.15), 2)
                new_price = round(base * random.uniform(0.88, 1.12), 2)
                ph = PriceHistory(
                    product_id=product.id,
                    channel_id=channel.id,
                    old_price=old_price,
                    new_price=new_price,
                    reason=random.choice(price_reasons),
                    decided_by=random.choice([DecidedBy.AGENT, DecidedBy.AGENT, DecidedBy.HUMAN]),
                    created_at=random_past(30),
                )
                db.add(ph)
        await db.flush()

        # --- Agent Configs ---
        agent_configs_data = [
            (
                AgentType.PRICING, True,
                AutonomyLevel.MEDIUM, 8.0, 100,
                {"strategy": "competitive", "min_margin_pct": 25},
            ),
            (
                AgentType.INVENTORY, True,
                AutonomyLevel.HIGH, 5.0, 200,
                {"auto_reorder": True, "safety_stock_days": 7},
            ),
            (
                AgentType.ANALYTICS, True,
                AutonomyLevel.HIGH, 5.0, 50,
                {
                    "report_frequency": "daily",
                    "anomaly_threshold": 2.5,
                },
            ),
            (
                AgentType.SAFETY, True,
                AutonomyLevel.LOW, 3.0, 30,
                {
                    "max_revenue_impact": 5000,
                    "require_approval": True,
                },
            ),
        ]
        for at, enabled, autonomy, max_pct, max_actions, config in agent_configs_data:
            ac = AgentConfig(
                merchant_id=merchant.id,
                agent_type=at,
                enabled=enabled,
                autonomy_level=autonomy,
                max_price_change_pct=max_pct,
                max_daily_actions=max_actions,
                config_json=json.dumps(config),
            )
            db.add(ac)
        await db.flush()

        # --- Agent Actions (50+) ---
        action_templates = [
            # (agent_type, action_type, desc_template, risk_level)
            (
                AgentType.PRICING, "price_adjustment",
                "Adjusted price for {product} on {channel}"
                " from ${old:.2f} to ${new:.2f}",
                RiskLevel.LOW,
            ),
            (
                AgentType.PRICING, "price_adjustment",
                "Significant price change for {product}:"
                " ${old:.2f} -> ${new:.2f}"
                " ({pct:.1f}% change)",
                RiskLevel.MEDIUM,
            ),
            (
                AgentType.PRICING, "competitive_match",
                "Matched competitor price for {product}"
                " on {channel}",
                RiskLevel.LOW,
            ),
            (
                AgentType.PRICING, "margin_optimization",
                "Increased margin on {product}"
                " by {pct:.1f}% across all channels",
                RiskLevel.MEDIUM,
            ),
            (
                AgentType.INVENTORY, "reorder_alert",
                "Stock below reorder point for {product}"
                " on {channel} ({qty} remaining)",
                RiskLevel.MEDIUM,
            ),
            (
                AgentType.INVENTORY, "auto_reorder",
                "Placed reorder for {qty} units"
                " of {product}",
                RiskLevel.LOW,
            ),
            (
                AgentType.INVENTORY, "allocation_shift",
                "Shifted {qty} units of {product}"
                " from {channel} to {channel2}",
                RiskLevel.MEDIUM,
            ),
            (
                AgentType.INVENTORY, "overstock_alert",
                "Overstock detected for {product}"
                " on {channel}: {qty} units"
                " (10x reorder point)",
                RiskLevel.HIGH,
            ),
            (
                AgentType.ANALYTICS, "trend_detected",
                "Upward sales trend detected for"
                " {product} (+{pct:.1f}% week over week)",
                RiskLevel.LOW,
            ),
            (
                AgentType.ANALYTICS, "anomaly_detected",
                "Price anomaly detected on {channel}"
                " for {product}",
                RiskLevel.HIGH,
            ),
            (
                AgentType.ANALYTICS, "report_generated",
                "Weekly performance report generated"
                " for all channels",
                RiskLevel.LOW,
            ),
            (
                AgentType.ANALYTICS, "forecast_update",
                "Updated 30-day demand forecast for"
                " {product}: {qty} units expected",
                RiskLevel.LOW,
            ),
            (
                AgentType.SAFETY, "risk_assessment",
                "High-value price change reviewed for"
                " {product} (${old:.2f} -> ${new:.2f})",
                RiskLevel.HIGH,
            ),
            (
                AgentType.SAFETY, "rate_limit_warning",
                "Agent {agent} approaching daily action"
                " limit ({count}/{max})",
                RiskLevel.MEDIUM,
            ),
            (
                AgentType.SAFETY, "compliance_check",
                "All price changes within configured"
                " bounds for {channel}",
                RiskLevel.LOW,
            ),
        ]

        statuses_weights = [
            (ActionStatus.EXECUTED, 40),
            (ActionStatus.APPROVED, 15),
            (ActionStatus.PROPOSED, 10),
            (ActionStatus.REJECTED, 5),
        ]
        statuses_pool = []
        for s, w in statuses_weights:
            statuses_pool.extend([s] * w)

        for i in range(65):
            template = random.choice(action_templates)
            product = random.choice(products)
            channel = random.choice(channels)
            channel2 = random.choice([c for c in channels if c != channel])
            old_price = round(product.current_price * random.uniform(0.9, 1.1), 2)
            new_price = round(product.current_price * random.uniform(0.92, 1.08), 2)
            pct = abs(new_price - old_price) / old_price * 100
            qty = random.randint(10, 500)

            desc = template[2].format(
                product=product.name,
                channel=channel.name.value.title(),
                channel2=channel2.name.value.title(),
                old=old_price,
                new=new_price,
                pct=pct,
                qty=qty,
                agent="pricing",
                count=random.randint(30, 90),
                max=100,
            )

            action = AgentAction(
                merchant_id=merchant.id,
                agent_type=template[0],
                action_type=template[1],
                description=desc,
                risk_level=template[3],
                status=random.choice(statuses_pool),
                metadata_json=json.dumps({
                    "product_id": product.id,
                    "channel_id": channel.id,
                    "details": {"old_price": old_price, "new_price": new_price},
                }),
                created_at=random_past(30),
            )
            db.add(action)
        await db.flush()

        # --- Alerts ---
        alerts_data = [
            (
                AlertType.INVENTORY,
                AlertSeverity.WARNING,
                "Low Stock: Wireless Earbuds Pro",
                "Stock for Wireless Earbuds Pro on eBay"
                " is below reorder point"
                " (120 units, reorder at 150).",
            ),
            (
                AlertType.PRICE,
                AlertSeverity.INFO,
                "Price Optimization Complete",
                "Pricing agent completed daily optimization"
                " cycle. 12 adjustments made"
                " across 3 channels.",
            ),
            (
                AlertType.ANOMALY,
                AlertSeverity.CRITICAL,
                "Unusual Price Drop Detected",
                "Smart Watch Ultra price on Amazon dropped"
                " 15% below market average."
                " Manual review recommended.",
            ),
            (
                AlertType.SYSTEM,
                AlertSeverity.INFO,
                "Daily Report Ready",
                "Your daily analytics report for"
                " March 8, 2026 is ready to view.",
            ),
            (
                AlertType.INVENTORY,
                AlertSeverity.CRITICAL,
                "Reorder Required: USB-C Hub",
                "USB-C Hub 7-in-1 stock critically low"
                " on Shopify. Only 12 units available"
                " after reservations.",
            ),
            (
                AlertType.PRICE,
                AlertSeverity.WARNING,
                "Margin Below Threshold",
                "Mechanical Keyboard RGB margin dropped"
                " to 22% on Amazon, below the 25%"
                " minimum threshold.",
            ),
            (
                AlertType.SYSTEM,
                AlertSeverity.INFO,
                "Integration Sync Complete",
                "All channel integrations synced"
                " successfully. Last sync:"
                " 15 minutes ago.",
            ),
            (
                AlertType.ANOMALY,
                AlertSeverity.WARNING,
                "Traffic Spike Detected",
                "Shopify store traffic increased 340%"
                " in the last hour. Possible viral"
                " product or promotion leak.",
            ),
        ]
        for alert_type, severity, title, message in alerts_data:
            alert = Alert(
                merchant_id=merchant.id,
                type=alert_type,
                severity=severity,
                title=title,
                message=message,
                acknowledged=random.choice([True, False, False]),
                created_at=random_past(7),
            )
            db.add(alert)
        await db.flush()

        # --- Orders (200 realistic orders over last 30 days) ---
        customer_domains = ["gmail.com", "yahoo.com", "outlook.com", "icloud.com", "hotmail.com"]
        first_names = [
            "alice", "bob", "carol", "dave", "eve",
            "frank", "grace", "hank", "iris", "jack",
            "kate", "liam", "mia", "noah", "olivia",
            "peter", "quinn", "rosa", "sam", "tina",
        ]
        order_statuses_pool = (
            [OrderStatus.CONFIRMED] * 40
            + [OrderStatus.SHIPPED] * 25
            + [OrderStatus.DELIVERED] * 20
            + [OrderStatus.PENDING] * 8
            + [OrderStatus.CANCELLED] * 5
            + [OrderStatus.REFUNDED] * 2
        )

        for i in range(200):
            product = random.choice(products)
            channel = random.choice(channels)
            qty = random.choices([1, 2, 3, 4, 5], weights=[50, 25, 12, 8, 5])[0]
            # Small price variation per order (sales, promos, etc.)
            unit_price = round(product.current_price * random.uniform(0.92, 1.05), 2)
            total = round(unit_price * qty, 2)
            fname = random.choice(first_names)
            domain = random.choice(customer_domains)
            order_date = random_past(30)

            order = Order(
                merchant_id=merchant.id,
                channel_id=channel.id,
                product_id=product.id,
                external_order_id=f"{channel.name.value[:3].upper()}-{1000 + i}",
                quantity=qty,
                unit_price=unit_price,
                total=total,
                status=random.choice(order_statuses_pool),
                currency="USD",
                customer_email=f"{fname}{random.randint(1, 999)}@{domain}",
                order_date=order_date,
            )
            db.add(order)
        await db.flush()

        # --- Integrations ---
        integrations_data = [
            (
                IntegrationProvider.SHOPIFY,
                IntegrationStatus.ACTIVE,
                NOW - timedelta(minutes=15),
                {
                    "store": "techgear-direct.myshopify.com",
                    "scopes": [
                        "read_products",
                        "write_products",
                        "read_orders",
                    ],
                },
            ),
            (
                IntegrationProvider.AMAZON,
                IntegrationStatus.ACTIVE,
                NOW - timedelta(minutes=22),
                {
                    "marketplace": "US",
                    "mws_auth_token": "amzn.mws.********",
                },
            ),
            (
                IntegrationProvider.STRIPE,
                IntegrationStatus.ACTIVE,
                NOW - timedelta(hours=1),
                {
                    "account_id": "acct_********",
                    "webhook_secret": "whsec_********",
                },
            ),
        ]
        for provider, int_status, last_sync, config in integrations_data:
            integration = Integration(
                merchant_id=merchant.id,
                provider=provider,
                status=int_status,
                last_sync=last_sync,
                config_json=json.dumps(config),
            )
            db.add(integration)
        await db.flush()

        await db.commit()

    print("Seed data created successfully!")
    print("  - 1 merchant: TechGear Direct")
    print("  - 1 user: admin@techgear.com / password123")
    print("  - 5 products across 3 channels")
    print("  - 15 inventory records")
    print("  - 65+ agent actions")
    print("  - 8 alerts")
    print("  - 3 integrations")
    print("  - 4 agent configs")
    print("  - 200 orders across all channels")
    print("  - 40+ price history entries")


if __name__ == "__main__":
    asyncio.run(seed())
