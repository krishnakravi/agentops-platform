"""Internal analytics query tools for aggregated data analysis."""

from __future__ import annotations

from datetime import datetime
from typing import Any

import structlog

logger = structlog.get_logger()


class AnalyticsTools:
    """Query the internal analytics database (PostgreSQL).

    Parameters
    ----------
    pool:
        asyncpg connection pool (or compatible mock).
    """

    def __init__(self, pool: Any) -> None:
        self._pool = pool

    async def get_sales_summary(
        self,
        merchant_id: str,
        start_date: datetime,
        end_date: datetime,
        channel: str | None = None,
    ) -> dict[str, Any]:
        """Aggregate sales metrics for a date range."""
        channel_clause = "AND channel = $4" if channel else ""
        params: list[Any] = [merchant_id, start_date, end_date]
        if channel:
            params.append(channel)
        query = f"""
            SELECT
                COUNT(*) AS total_orders,
                COALESCE(SUM(total_amount), 0) AS total_revenue,
                COALESCE(AVG(total_amount), 0) AS avg_order_value,
                COALESCE(SUM(total_amount - cost_amount), 0) AS gross_profit
            FROM orders
            WHERE merchant_id = $1
              AND created_at >= $2
              AND created_at < $3
              {channel_clause}
        """
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(query, *params)
        return dict(row) if row else {}

    async def get_product_performance(
        self,
        merchant_id: str,
        start_date: datetime,
        end_date: datetime,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        """Top products by revenue in a period."""
        query = """
            SELECT
                product_id,
                product_name,
                SUM(quantity) AS units_sold,
                SUM(line_total) AS revenue,
                SUM(line_total - line_cost) AS profit
            FROM order_lines
            WHERE merchant_id = $1
              AND created_at >= $2
              AND created_at < $3
            GROUP BY product_id, product_name
            ORDER BY revenue DESC
            LIMIT $4
        """
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(query, merchant_id, start_date, end_date, limit)
        return [dict(r) for r in rows]

    async def get_channel_breakdown(
        self,
        merchant_id: str,
        start_date: datetime,
        end_date: datetime,
    ) -> list[dict[str, Any]]:
        """Revenue breakdown by sales channel."""
        query = """
            SELECT
                channel,
                COUNT(*) AS order_count,
                SUM(total_amount) AS revenue,
                AVG(total_amount) AS avg_order_value
            FROM orders
            WHERE merchant_id = $1
              AND created_at >= $2
              AND created_at < $3
            GROUP BY channel
            ORDER BY revenue DESC
        """
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(query, merchant_id, start_date, end_date)
        return [dict(r) for r in rows]

    async def get_sales_velocity(
        self,
        merchant_id: str,
        product_id: str,
        days: int = 30,
    ) -> dict[str, Any]:
        """Calculate daily sales velocity for a product."""
        query = """
            SELECT
                COUNT(*) AS total_orders,
                SUM(quantity) AS total_units,
                SUM(quantity)::float / GREATEST($3, 1) AS daily_velocity
            FROM order_lines
            WHERE merchant_id = $1
              AND product_id = $2
              AND created_at >= now() - ($3 || ' days')::interval
        """
        async with self._pool.acquire() as conn:
            row = await conn.fetchrow(query, merchant_id, product_id, days)
        return dict(row) if row else {}

    async def detect_anomalies(
        self,
        merchant_id: str,
        metric: str = "daily_revenue",
        threshold_std: float = 2.0,
    ) -> list[dict[str, Any]]:
        """Detect statistical anomalies in daily metrics.

        Returns days where the metric deviates more than *threshold_std*
        standard deviations from the 30-day rolling average.
        """
        query = """
            WITH daily AS (
                SELECT
                    DATE(created_at) AS day,
                    SUM(total_amount) AS value
                FROM orders
                WHERE merchant_id = $1
                  AND created_at >= now() - interval '60 days'
                GROUP BY DATE(created_at)
            ),
            stats AS (
                SELECT
                    AVG(value) AS mean_val,
                    STDDEV(value) AS std_val
                FROM daily
            )
            SELECT d.day, d.value, s.mean_val, s.std_val,
                   ABS(d.value - s.mean_val) / GREATEST(s.std_val, 0.01) AS z_score
            FROM daily d, stats s
            WHERE ABS(d.value - s.mean_val) / GREATEST(s.std_val, 0.01) > $2
            ORDER BY d.day DESC
        """
        async with self._pool.acquire() as conn:
            rows = await conn.fetch(query, merchant_id, threshold_std)
        return [dict(r) for r in rows]
